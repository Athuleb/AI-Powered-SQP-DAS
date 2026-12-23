"""Create the first administrator from an explicit development command.

There is no public endpoint for this. The command requires INITIAL_ADMIN_SECRET
and refuses to run in production or when any administrator already exists.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import constant_time_equals, hash_password, validate_password_strength
from app.models.enums import Role
from app.models.user import User


class BootstrapError(Exception):
    pass


def create_initial_admin(
    db: Session,
    *,
    email: str,
    full_name: str,
    password: str,
    secret: str,
) -> User:
    if settings.is_production:
        raise BootstrapError("Refusing to create an administrator when ENVIRONMENT=production.")

    configured = settings.INITIAL_ADMIN_SECRET.strip()
    if not configured:
        raise BootstrapError(
            "Set INITIAL_ADMIN_SECRET in backend/.env before running this command."
        )
    if not secret or not constant_time_equals(secret, configured):
        raise BootstrapError("The initial admin setup secret is incorrect.")

    email = email.strip().lower()
    full_name = full_name.strip()
    if not full_name:
        raise BootstrapError("Full name is required.")
    if "@" not in email or email.startswith("@") or email.endswith("@"):
        raise BootstrapError("Enter a valid email address.")
    try:
        validate_password_strength(password)
    except ValueError as exc:
        raise BootstrapError(str(exc)) from exc

    existing_admin = db.scalars(select(User.id).where(User.role == Role.ADMIN.value).limit(1)).first()
    if existing_admin is not None:
        raise BootstrapError(
            "An administrator already exists. This command only creates the first one."
        )
    if db.scalars(select(User.id).where(User.email == email).limit(1)).first() is not None:
        raise BootstrapError("That email is already registered.")

    user = User(
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
        role=Role.ADMIN.value,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
