"""Single source of truth for "who may do what".

Endpoint-level checks (is this role allowed to call the endpoint at all) are
expressed with the role sets below and applied by `app/api/deps.py`.
Record-level checks (may *this* user touch *this* issue / supplier) are the
functions at the bottom; services call them so the rules live in one place.

The mobile app receives the result of these checks (e.g. `permissions` on an
issue) instead of re-implementing them, and the backend enforces them
regardless of what the UI shows.
"""

from app.models.enums import Role
from app.models.quality_issue import QualityIssue
from app.models.user import User

ADMIN_ROLES = frozenset({Role.ADMIN})
MANAGER_ROLES = frozenset({Role.ADMIN, Role.QUALITY_MANAGER})
# Everyone who works for the buyer (not for a supplier).
INTERNAL_ROLES = frozenset({Role.ADMIN, Role.QUALITY_MANAGER, Role.QUALITY_ENGINEER})


def has_role(user: User, roles: frozenset[Role]) -> bool:
    return user.role in roles


def is_supplier_user(user: User) -> bool:
    return user.role == Role.SUPPLIER_USER


# --- suppliers -----------------------------------------------------------------


def can_view_supplier(user: User, supplier_id: int) -> bool:
    if is_supplier_user(user):
        return user.supplier_id is not None and user.supplier_id == supplier_id
    return has_role(user, INTERNAL_ROLES)


def can_manage_suppliers(user: User) -> bool:
    return has_role(user, MANAGER_ROLES)


# --- quality issues ------------------------------------------------------------


def can_view_issue(user: User, issue: QualityIssue) -> bool:
    if is_supplier_user(user):
        return user.supplier_id is not None and user.supplier_id == issue.supplier_id
    return has_role(user, INTERNAL_ROLES)


def can_create_issue(user: User) -> bool:
    return has_role(user, INTERNAL_ROLES)


def can_edit_issue(user: User, issue: QualityIssue) -> bool:
    """Admins and managers edit anything; engineers only issues assigned to them."""
    if has_role(user, MANAGER_ROLES):
        return True
    return user.role == Role.QUALITY_ENGINEER and issue.assigned_engineer_id == user.id


def can_change_issue_status(user: User, issue: QualityIssue) -> bool:
    return can_edit_issue(user, issue)


def can_assign_issue(user: User) -> bool:
    return has_role(user, MANAGER_ROLES)


# --- documents -----------------------------------------------------------------------
# ADMIN / QUALITY_MANAGER: everything (only ADMIN may delete).
# QUALITY_ENGINEER: sees all documents; uploads to suppliers and to issues they may edit
#   (or unattached); manages documents they uploaded or that belong to an issue they may edit.
# SUPPLIER_USER: sees, downloads and uploads documents of their own supplier only.


def can_view_document(user: User, document) -> bool:
    if is_supplier_user(user):
        return user.supplier_id is not None and document.supplier_id == user.supplier_id
    return has_role(user, INTERNAL_ROLES)


def can_upload_document(user: User, supplier_id: int | None, issue: QualityIssue | None) -> bool:
    """May `user` attach a new document to this supplier / issue (either may be None)?"""
    if is_supplier_user(user):
        return user.supplier_id is not None and supplier_id == user.supplier_id
    if has_role(user, MANAGER_ROLES):
        return True
    if user.role == Role.QUALITY_ENGINEER:
        return issue is None or can_edit_issue(user, issue)
    return False


def can_manage_document(user: User, document) -> bool:
    """Edit metadata, archive / restore, reprocess."""
    if has_role(user, MANAGER_ROLES):
        return True
    if user.role == Role.QUALITY_ENGINEER:
        if document.uploaded_by_id == user.id:
            return True
        return document.quality_issue is not None and can_edit_issue(user, document.quality_issue)
    return False


def can_delete_document(user: User) -> bool:
    return has_role(user, ADMIN_ROLES)
