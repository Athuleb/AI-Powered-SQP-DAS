import math
from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core import permissions
from app.core.errors import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.models.enums import IssueSeverity, IssueStatus, Role
from app.models.quality_issue import QualityIssue, issue_number_seq
from app.models.supplier import Supplier
from app.models.user import User
from app.schemas.quality_issue import (
    IssuePermissions,
    QualityIssueCreate,
    QualityIssueDetailOut,
    QualityIssueOut,
    QualityIssuePage,
    QualityIssueUpdate,
)
from app.schemas.document import DocumentCounts
from app.services import issue_workflow
from app.services.documents.document_service import document_counts
from app.services.query_utils import like_pattern

NULLABLE_TEXT_FIELDS = ("drawing_number", "material")

# Related rows needed to build API responses; loaded eagerly to avoid lazy loads.
_EAGER = (
    joinedload(QualityIssue.supplier),
    joinedload(QualityIssue.assigned_engineer),
    joinedload(QualityIssue.created_by),
    joinedload(QualityIssue.updated_by),
)


# --- reads -----------------------------------------------------------------------


def _load(db: Session, issue_id: int) -> QualityIssue | None:
    # populate_existing: after a write the session still holds the old related
    # objects (e.g. assigned_engineer); re-read them so responses reflect the change.
    return db.scalars(
        select(QualityIssue)
        .options(*_EAGER)
        .where(QualityIssue.id == issue_id)
        .execution_options(populate_existing=True)
    ).first()


def get_issue_model(db: Session, user: User, issue_id: int) -> QualityIssue:
    """Fetch an issue the user may see; unknown and hidden issues are both "not found"."""
    issue = _load(db, issue_id)
    if issue is None or not permissions.can_view_issue(user, issue):
        raise NotFoundError("Quality issue not found.")
    return issue


def to_detail(
    issue: QualityIssue, user: User, counts: DocumentCounts | None = None
) -> QualityIssueDetailOut:
    can_change = permissions.can_change_issue_status(user, issue)
    return QualityIssueDetailOut(
        **QualityIssueOut.model_validate(issue).model_dump(),
        allowed_statuses=issue_workflow.allowed_next_statuses(issue.status) if can_change else [],
        permissions=IssuePermissions(
            can_edit=permissions.can_edit_issue(user, issue),
            can_change_status=can_change,
            can_assign=permissions.can_assign_issue(user),
        ),
        document_counts=counts or DocumentCounts(),
    )


def get_issue(db: Session, user: User, issue_id: int) -> QualityIssueDetailOut:
    issue = get_issue_model(db, user, issue_id)
    return to_detail(issue, user, document_counts(db, quality_issue_id=issue.id))


def list_issues(
    db: Session,
    user: User,
    *,
    page: int,
    limit: int,
    status: IssueStatus | None = None,
    severity: IssueSeverity | None = None,
    supplier_id: int | None = None,
    assigned_engineer_id: int | None = None,
    search: str | None = None,
) -> QualityIssuePage:
    conditions = []
    if permissions.is_supplier_user(user):
        # Scoped in SQL so other suppliers' rows are never even loaded.
        conditions.append(QualityIssue.supplier_id == (user.supplier_id or -1))
    if status is not None:
        conditions.append(QualityIssue.status == status.value)
    if severity is not None:
        conditions.append(QualityIssue.severity == severity.value)
    if supplier_id is not None:
        conditions.append(QualityIssue.supplier_id == supplier_id)
    if assigned_engineer_id is not None:
        conditions.append(QualityIssue.assigned_engineer_id == assigned_engineer_id)

    base = select(QualityIssue).join(Supplier, QualityIssue.supplier_id == Supplier.id)
    if search and search.strip():
        pattern = like_pattern(search)
        conditions.append(
            or_(
                QualityIssue.issue_number.ilike(pattern, escape="\\"),
                QualityIssue.title.ilike(pattern, escape="\\"),
                QualityIssue.part_number.ilike(pattern, escape="\\"),
                QualityIssue.part_name.ilike(pattern, escape="\\"),
                QualityIssue.defect_type.ilike(pattern, escape="\\"),
                Supplier.name.ilike(pattern, escape="\\"),
            )
        )

    total = db.scalar(select(func.count()).select_from(base.where(*conditions).subquery())) or 0
    rows = db.scalars(
        base.options(*_EAGER)
        .where(*conditions)
        .order_by(QualityIssue.reported_date.desc(), QualityIssue.id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
    ).unique().all()

    return QualityIssuePage(
        items=[QualityIssueOut.model_validate(issue) for issue in rows],
        total=total,
        page=page,
        limit=limit,
        pages=math.ceil(total / limit) if total else 0,
    )


# --- writes ----------------------------------------------------------------------


def _validate_assignee(db: Session, assignee_id: int | None) -> None:
    if assignee_id is None:
        return
    assignee = db.get(User, assignee_id)
    if assignee is None or assignee.role != Role.QUALITY_ENGINEER or not assignee.is_active:
        raise BadRequestError("The assignee must be an active quality engineer.")


def next_issue_number(db: Session) -> str:
    sequence_value = db.execute(select(issue_number_seq.next_value())).scalar_one()
    return f"QIR-{date.today().year}-{sequence_value:03d}"


def create_issue(db: Session, user: User, data: QualityIssueCreate) -> QualityIssueDetailOut:
    if not permissions.can_create_issue(user):
        raise ForbiddenError("You do not have permission to create quality issues.")
    if db.get(Supplier, data.supplier_id) is None:
        raise BadRequestError("The selected supplier does not exist.")

    assignee_id = data.assigned_engineer_id
    if user.role == Role.QUALITY_ENGINEER:
        # Engineers own what they raise; only managers and admins assign to others.
        if assignee_id not in (None, user.id):
            raise ForbiddenError("Only a quality manager or admin can assign issues to others.")
        assignee_id = user.id
    _validate_assignee(db, assignee_id)

    reported = data.reported_date or date.today()
    issue = QualityIssue(
        issue_number=next_issue_number(db),
        supplier_id=data.supplier_id,
        title=data.title,
        description=data.description,
        part_number=data.part_number,
        part_name=data.part_name,
        defect_type=data.defect_type,
        drawing_number=data.drawing_number or None,
        material=data.material or None,
        quantity_inspected=data.quantity_inspected,
        quantity_affected=data.quantity_affected,
        severity=data.severity.value,
        status=IssueStatus.OPEN.value,
        reported_date=reported,
        due_date=data.due_date,
        assigned_engineer_id=assignee_id,
        created_by_id=user.id,
    )
    if issue.due_date and issue.due_date < reported:
        raise BadRequestError("dueDate cannot be earlier than reportedDate.")
    db.add(issue)
    db.commit()
    return get_issue(db, user, issue.id)


def update_issue(
    db: Session, user: User, issue_id: int, data: QualityIssueUpdate
) -> QualityIssueDetailOut:
    issue = get_issue_model(db, user, issue_id)
    if not permissions.can_edit_issue(user, issue):
        raise ForbiddenError("You do not have permission to edit this quality issue.")

    changes = data.changes()
    for field, value in changes.items():
        if field == "severity":
            value = value.value
        elif field in NULLABLE_TEXT_FIELDS:
            value = value or None
        setattr(issue, field, value)

    # The schema can only compare fields present in the request; re-check against stored values.
    if issue.due_date and issue.due_date < issue.reported_date:
        raise BadRequestError("dueDate cannot be earlier than reportedDate.")
    if (
        issue.quantity_inspected is not None
        and issue.quantity_affected is not None
        and issue.quantity_affected > issue.quantity_inspected
    ):
        raise BadRequestError("quantityAffected cannot exceed quantityInspected.")

    issue.updated_by_id = user.id
    db.commit()
    return get_issue(db, user, issue.id)


def change_status(
    db: Session, user: User, issue_id: int, target: IssueStatus
) -> QualityIssueDetailOut:
    issue = get_issue_model(db, user, issue_id)
    if not permissions.can_change_issue_status(user, issue):
        raise ForbiddenError("You do not have permission to change the status of this issue.")
    if not issue_workflow.can_transition(issue.status, target.value):
        allowed = ", ".join(issue_workflow.allowed_next_statuses(issue.status)) or "none"
        raise ConflictError(
            f"An issue in status {issue.status} cannot move to {target.value}. Allowed: {allowed}."
        )
    issue.status = target.value
    issue.updated_by_id = user.id
    db.commit()
    return get_issue(db, user, issue.id)


def assign_issue(
    db: Session, user: User, issue_id: int, engineer_id: int | None
) -> QualityIssueDetailOut:
    if not permissions.can_assign_issue(user):
        raise ForbiddenError("Only a quality manager or admin can assign issues.")
    issue = get_issue_model(db, user, issue_id)
    _validate_assignee(db, engineer_id)
    issue.assigned_engineer_id = engineer_id
    issue.updated_by_id = user.id
    db.commit()
    return get_issue(db, user, issue.id)
