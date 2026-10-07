from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.core import permissions
from app.models.enums import IssueSeverity, IssueStatus, SupplierStatus
from app.models.quality_issue import QualityIssue
from app.models.supplier import Supplier
from app.models.user import User
from app.schemas.dashboard import DashboardOut, DashboardStats
from app.schemas.quality_issue import QualityIssueOut
from app.services.issue_workflow import PENDING_ACTION_STATUSES, RESOLVED_STATUSES

RECENT_ISSUE_COUNT = 3


def get_dashboard(db: Session, user: User) -> DashboardOut:
    """Statistics and recent issues, always calculated from PostgreSQL.

    Supplier users only ever see numbers for their own supplier.
    """
    scope = []
    supplier_scope = []
    if permissions.is_supplier_user(user):
        linked = user.supplier_id or -1
        scope.append(QualityIssue.supplier_id == linked)
        supplier_scope.append(Supplier.id == linked)

    def count_issues(*conditions):
        return func.count().filter(*conditions)

    issue_row = db.execute(
        select(
            count_issues(QualityIssue.status == IssueStatus.OPEN.value),
            count_issues(QualityIssue.status == IssueStatus.UNDER_REVIEW.value),
            count_issues(
                QualityIssue.severity == IssueSeverity.CRITICAL.value,
                QualityIssue.status.not_in([s.value for s in RESOLVED_STATUSES]),
            ),
            count_issues(QualityIssue.status == IssueStatus.CLOSED.value),
            count_issues(QualityIssue.status.in_([s.value for s in PENDING_ACTION_STATUSES])),
        ).where(*scope)
    ).one()

    supplier_row = db.execute(
        select(
            func.count(),
            func.count().filter(Supplier.status == SupplierStatus.ACTIVE.value),
        ).where(*supplier_scope)
    ).one()

    recent = db.scalars(
        select(QualityIssue)
        .options(
            joinedload(QualityIssue.supplier),
            joinedload(QualityIssue.assigned_engineer),
            joinedload(QualityIssue.created_by),
            joinedload(QualityIssue.updated_by),
        )
        .where(*scope)
        .order_by(QualityIssue.reported_date.desc(), QualityIssue.id.desc())
        .limit(RECENT_ISSUE_COUNT)
    ).all()

    return DashboardOut(
        stats=DashboardStats(
            total_suppliers=supplier_row[0],
            active_suppliers=supplier_row[1],
            open_issues=issue_row[0],
            under_review=issue_row[1],
            critical_issues=issue_row[2],
            closed_issues=issue_row[3],
            pending_actions=issue_row[4],
        ),
        recent_issues=[QualityIssueOut.model_validate(issue) for issue in recent],
    )
