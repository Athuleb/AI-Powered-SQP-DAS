from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.errors import ConflictError, ForbiddenError, UnauthorizedError
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
    verify_password_dummy,
)
from app.models.enums import Role
from app.models.user import User
from app.schemas.auth import RegisterRequest, TokenResponse
from app.schemas.user import UserOut

# The only role public registration can ever produce. A SUPPLIER_USER that is not
# linked to a supplier can see no business data, so it is the least-privileged
# account; an admin must link or re-role it before it can do anything.
DEFAULT_REGISTRATION_ROLE = Role.SUPPLIER_USER

INVALID_CREDENTIALS = "Incorrect email or password."


def get_user_by_email(db: Session, email: str) -> User | None:
    stmt = select(User).options(joinedload(User.supplier)).where(User.email == email.lower())
    return db.scalars(stmt).first()


def get_user_by_id(db: Session, user_id: int) -> User | None:
    stmt = (
        select(User)
        .options(joinedload(User.supplier))
        .where(User.id == user_id)
        .execution_options(populate_existing=True)
    )
    return db.scalars(stmt).first()


def register_user(db: Session, data: RegisterRequest) -> User:
    if not settings.ALLOW_PUBLIC_REGISTRATION:
        raise ForbiddenError("Public registration is disabled. Ask an administrator for an account.")
    if data.role is not None and data.role != DEFAULT_REGISTRATION_ROLE:
        raise ForbiddenError(
            "Privileged roles cannot be requested during registration. "
            "An administrator assigns roles."
        )
    if get_user_by_email(db, data.email) is not None:
        raise ConflictError("An account with this email already exists.")

    user = User(
        full_name=data.full_name,
        email=data.email,
        password_hash=hash_password(data.password),
        role=DEFAULT_REGISTRATION_ROLE.value,
        company_name=data.company_name or None,
        phone=data.phone or None,
        is_active=True,
    )
    db.add(user)
    db.commit()
    return get_user_by_id(db, user.id)


def authenticate(db: Session, email: str, password: str) -> User:
    user = get_user_by_email(db, email)
    if user is None:
        verify_password_dummy(password)  # keep timing similar to the wrong-password path
        raise UnauthorizedError(INVALID_CREDENTIALS)
    if not verify_password(password, user.password_hash):
        raise UnauthorizedError(INVALID_CREDENTIALS)
    if not user.is_active:
        raise ForbiddenError("This account has been deactivated. Contact an administrator.")

    user.last_login = datetime.now(UTC)
    db.commit()
    return user


def build_token_response(user: User) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(user.id),
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserOut.model_validate(user),
    )
