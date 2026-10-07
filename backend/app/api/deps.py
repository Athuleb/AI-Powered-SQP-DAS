"""Reusable FastAPI dependencies for authentication and role checks.

Routes declare what they need (`Depends(require_admin)`, ...) and never
contain token or role logic themselves.
"""

from collections.abc import Callable

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core import permissions
from app.core.config import settings
from app.core.errors import ForbiddenError, UnauthorizedError
from app.core.security import TokenError, TokenExpiredError, decode_access_token
from app.database.connection import get_db
from app.models.enums import Role
from app.models.user import User
from app.services import auth_service

# Declares the Bearer scheme in OpenAPI so Swagger shows the "Authorize" button.
# `auto_error=False` lets us return our own consistent 401 body.
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_PREFIX}/auth/token",
    auto_error=False,
    description="Sign in with your e-mail (as username) and password, or paste a JWT from /auth/login.",
)


def get_current_user(
    token: str | None = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> User:
    """Resolve the authenticated, active user from the Bearer token."""
    if not token:
        raise UnauthorizedError("Not authenticated.")
    try:
        user_id = decode_access_token(token)
    except TokenExpiredError as exc:
        raise UnauthorizedError("Your session has expired. Please sign in again.") from exc
    except TokenError as exc:
        raise UnauthorizedError("Invalid authentication token.") from exc

    # The role is always read from the database, never from the token, so role
    # changes and deactivation take effect immediately.
    user = auth_service.get_user_by_id(db, user_id)
    if user is None or not user.is_active:
        raise UnauthorizedError("This account is no longer active. Please sign in again.")
    return user


def require_roles(*roles: Role) -> Callable[[User], User]:
    allowed = frozenset(roles)

    def dependency(user: User = Depends(get_current_user)) -> User:
        if not permissions.has_role(user, allowed):
            raise ForbiddenError("You do not have permission to perform this action.")
        return user

    return dependency


# Named role gates. Each includes the roles above it in the hierarchy.
require_admin = require_roles(*permissions.ADMIN_ROLES)
require_quality_manager = require_roles(*permissions.MANAGER_ROLES)  # manager or admin
require_quality_engineer = require_roles(*permissions.INTERNAL_ROLES)  # engineer, manager or admin
