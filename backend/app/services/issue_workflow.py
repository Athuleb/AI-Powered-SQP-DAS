"""Quality-issue status workflow, defined in exactly one place.

    OPEN -> UNDER_REVIEW -> CONTAINMENT -> CORRECTIVE_ACTION -> VERIFICATION -> CLOSED
              \\                                                          |
               +--> REJECTED                         (back to CORRECTIVE_ACTION if verification fails)

Later phases (e.g. approval steps once AI-generated reports exist) extend the
`TRANSITIONS` table; nothing else needs to change.
"""

from app.models.enums import IssueStatus as S

TRANSITIONS: dict[S, tuple[S, ...]] = {
    S.OPEN: (S.UNDER_REVIEW, S.REJECTED),
    S.UNDER_REVIEW: (S.CONTAINMENT, S.CORRECTIVE_ACTION, S.REJECTED, S.OPEN),
    S.CONTAINMENT: (S.CORRECTIVE_ACTION, S.UNDER_REVIEW),
    S.CORRECTIVE_ACTION: (S.VERIFICATION, S.CONTAINMENT),
    S.VERIFICATION: (S.CLOSED, S.CORRECTIVE_ACTION),
    S.CLOSED: (S.OPEN,),  # re-open
    S.REJECTED: (S.OPEN,),  # re-open
}

# Statuses in which the issue still needs work.
UNRESOLVED_STATUSES = (
    S.OPEN,
    S.UNDER_REVIEW,
    S.CONTAINMENT,
    S.CORRECTIVE_ACTION,
    S.VERIFICATION,
)
RESOLVED_STATUSES = (S.CLOSED, S.REJECTED)
# Statuses where a containment / corrective / verification step is pending.
PENDING_ACTION_STATUSES = (S.CONTAINMENT, S.CORRECTIVE_ACTION, S.VERIFICATION)


def allowed_next_statuses(current: str) -> list[str]:
    return [status.value for status in TRANSITIONS.get(S(current), ())]


def can_transition(current: str, target: str) -> bool:
    return target in allowed_next_statuses(current)
