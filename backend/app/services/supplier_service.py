from sqlalchemy import Integer, case, cast, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core import permissions
from app.core.errors import ConflictError, NotFoundError
from app.models.enums import SupplierStatus
from app.models.quality_issue import QualityIssue
from app.models.supplier import Supplier
from app.models.user import User
from app.schemas.quality_issue import QualityIssueOut
from app.schemas.supplier import (
    SupplierCreate,
    SupplierDetailOut,
    SupplierOut,
    SupplierUpdate,
)
from app.services.documents.document_service import document_counts
from app.services.issue_workflow import RESOLVED_STATUSES
from app.services.query_utils import like_pattern

CODE_PREFIX = "SUP-"
OPTIONAL_TEXT_FIELDS = (
    "company_name",
    "contact_person",
    "email",
    "phone",
    "address",
    "city",
    "state",
    "country",
)
IssueCounts = dict[int, tuple[int, int]]


def _issue_counts(db: Session, supplier_ids: list[int] | None = None) -> IssueCounts:
    """Map supplier id -> (total issues, open issues). "Open" = not CLOSED / REJECTED."""
    resolved = [status.value for status in RESOLVED_STATUSES]
    is_open = case((QualityIssue.status.not_in(resolved), 1), else_=0)
    stmt = select(QualityIssue.supplier_id, func.count(), func.sum(is_open)).group_by(
        QualityIssue.supplier_id
    )
    if supplier_ids is not None:
        stmt = stmt.where(QualityIssue.supplier_id.in_(supplier_ids))
    return {sid: (total, int(open_count or 0)) for sid, total, open_count in db.execute(stmt).all()}


def _to_out(supplier: Supplier, counts: IssueCounts) -> SupplierOut:
    total, open_count = counts.get(supplier.id, (0, 0))
    out = SupplierOut.model_validate(supplier)
    out.total_issues = total
    out.open_issues = open_count
    out.closed_issues = total - open_count
    return out


def _visible_or_404(user: User, supplier_id: int) -> None:
    # 404 (not 403) for other suppliers' records so their existence is not revealed.
    if not permissions.can_view_supplier(user, supplier_id):
        raise NotFoundError("Supplier not found.")


def list_suppliers(
    db: Session,
    user: User,
    *,
    search: str | None = None,
    status: SupplierStatus | None = None,
) -> list[SupplierOut]:
    stmt = select(Supplier).order_by(Supplier.supplier_code)
    if permissions.is_supplier_user(user):
        # A supplier user sees only their own supplier (nothing if not linked yet).
        stmt = stmt.where(Supplier.id == (user.supplier_id or -1))
    if status is not None:
        stmt = stmt.where(Supplier.status == status.value)
    if search and search.strip():
        pattern = like_pattern(search)
        stmt = stmt.where(
            or_(
                Supplier.name.ilike(pattern, escape="\\"),
                Supplier.supplier_code.ilike(pattern, escape="\\"),
                Supplier.company_name.ilike(pattern, escape="\\"),
                Supplier.city.ilike(pattern, escape="\\"),
                Supplier.state.ilike(pattern, escape="\\"),
                Supplier.country.ilike(pattern, escape="\\"),
            )
        )
    suppliers = list(db.scalars(stmt).all())
    counts = _issue_counts(db, [supplier.id for supplier in suppliers])
    return [_to_out(supplier, counts) for supplier in suppliers]


def _get_supplier(db: Session, supplier_id: int) -> Supplier:
    supplier = db.get(Supplier, supplier_id)
    if supplier is None:
        raise NotFoundError("Supplier not found.")
    return supplier


def get_supplier_detail(db: Session, user: User, supplier_id: int) -> SupplierDetailOut:
    _visible_or_404(user, supplier_id)
    supplier = _get_supplier(db, supplier_id)
    recent = db.scalars(
        select(QualityIssue)
        .options(
            joinedload(QualityIssue.supplier),
            joinedload(QualityIssue.assigned_engineer),
            joinedload(QualityIssue.created_by),
            joinedload(QualityIssue.updated_by),
        )
        .where(QualityIssue.supplier_id == supplier_id)
        .order_by(QualityIssue.reported_date.desc(), QualityIssue.id.desc())
        .limit(5)
    ).all()
    summary = _to_out(supplier, _issue_counts(db, [supplier_id]))
    return SupplierDetailOut(
        **summary.model_dump(),
        recent_issues=[QualityIssueOut.model_validate(issue) for issue in recent],
        document_counts=document_counts(db, supplier_id=supplier_id),
    )


def _next_supplier_code(db: Session) -> str:
    number = db.scalar(
        select(func.max(cast(func.substring(Supplier.supplier_code, r"^SUP-([0-9]+)$"), Integer)))
    )
    return f"{CODE_PREFIX}{(number or 0) + 1:03d}"


def _ensure_code_free(db: Session, code: str, *, except_id: int | None = None) -> None:
    existing = db.scalars(select(Supplier).where(Supplier.supplier_code == code)).first()
    if existing is not None and existing.id != except_id:
        raise ConflictError(f"Supplier code {code} is already in use.")


def _summary(db: Session, supplier_id: int) -> SupplierOut:
    supplier = _get_supplier(db, supplier_id)
    return _to_out(supplier, _issue_counts(db, [supplier_id]))


def create_supplier(db: Session, data: SupplierCreate) -> SupplierOut:
    code = data.supplier_code.upper() if data.supplier_code else _next_supplier_code(db)
    _ensure_code_free(db, code)
    supplier = Supplier(
        supplier_code=code,
        name=data.name,
        status=data.status.value,
        quality_rating=data.quality_rating,
        **{field: getattr(data, field) or None for field in OPTIONAL_TEXT_FIELDS},
    )
    db.add(supplier)
    db.commit()
    return _summary(db, supplier.id)


def update_supplier(db: Session, supplier_id: int, data: SupplierUpdate) -> SupplierOut:
    supplier = _get_supplier(db, supplier_id)
    changes = data.changes()
    if "supplier_code" in changes:
        changes["supplier_code"] = changes["supplier_code"].upper()
        _ensure_code_free(db, changes["supplier_code"], except_id=supplier.id)
    for field, value in changes.items():
        setattr(supplier, field, (value or None) if field in OPTIONAL_TEXT_FIELDS else value)
    db.commit()
    return _summary(db, supplier.id)


def set_supplier_status(db: Session, supplier_id: int, status: SupplierStatus) -> SupplierOut:
    supplier = _get_supplier(db, supplier_id)
    supplier.status = status.value
    db.commit()
    return _summary(db, supplier.id)
