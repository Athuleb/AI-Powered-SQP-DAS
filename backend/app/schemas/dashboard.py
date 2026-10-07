from app.schemas.base import CamelModel
from app.schemas.quality_issue import QualityIssueOut


class DashboardStats(CamelModel):
    """All counters are computed from PostgreSQL on every request."""

    total_suppliers: int
    active_suppliers: int
    open_issues: int  # status OPEN (raised, not yet picked up)
    under_review: int  # status UNDER_REVIEW
    critical_issues: int  # severity CRITICAL and not yet CLOSED / REJECTED
    closed_issues: int  # status CLOSED
    pending_actions: int  # status CONTAINMENT, CORRECTIVE_ACTION or VERIFICATION


class DashboardOut(CamelModel):
    stats: DashboardStats
    recent_issues: list[QualityIssueOut]
