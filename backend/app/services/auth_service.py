from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import (
    DEFAULT_PROTOTYPE_VERIFICATION_CODE,
    PROTOTYPE_VERIFICATION_NOTICE,
    settings,
)
from app.core.errors import BadRequestError, ConflictError, ForbiddenError, UnauthorizedError
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
    verify_password_dummy,
)
from app.models.enums import Role, SupplierStatus
from app.models.supplier import Supplier
from app.models.user import User
from app.schemas.auth import RegisterRequest, RegistrationOptionsOut, RegistrationSupplierOut, TokenResponse
from app.schemas.user import UserOut

# Roles a visitor may request. Admin is never included. Quality Manager is added
# only when ALLOW_PUBLIC_MANAGER_REGISTRATION is turned on.
_ALWAYS_PUBLIC_ROLES = frozenset({Role.QUALITY_ENGINEER, Role.SUPPLIER_USER})

INVALID_CREDENTIALS = "Incorrect email or password."
MANAGER_APPROVAL_MESSAGE = "Quality Manager accounts require administrator approval."
ADMIN_REGISTRATION_MESSAGE = "Admin accounts cannot be created through public registration."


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


def public_registration_roles() -> frozenset[Role]:
    roles = set(_ALWAYS_PUBLIC_ROLES)
    if settings.ALLOW_PUBLIC_MANAGER_REGISTRATION:
        roles.add(Role.QUALITY_MANAGER)
    return frozenset(roles)


def registration_options(db: Session) -> RegistrationOptionsOut:
    suppliers = db.scalars(
        select(Supplier)
        .where(Supplier.status == SupplierStatus.ACTIVE.value)
        .order_by(Supplier.name, Supplier.id)
    ).all()
    return RegistrationOptionsOut(
        registration_enabled=settings.ALLOW_PUBLIC_REGISTRATION,
        roles=sorted(public_registration_roles(), key=lambda role: role.value),
        manager_requires_approval=not settings.ALLOW_PUBLIC_MANAGER_REGISTRATION,
        suppliers=[
            RegistrationSupplierOut(id=supplier.id, name=supplier.name, supplier_code=supplier.supplier_code)
            for supplier in suppliers
        ],
        notice=PROTOTYPE_VERIFICATION_NOTICE,
    )


def register_user(db: Session, data: RegisterRequest) -> User:
    if settings.is_production and settings.PROTOTYPE_VERIFICATION_CODE == DEFAULT_PROTOTYPE_VERIFICATION_CODE:
        raise ForbiddenError(
            "Public registration is disabled while the default prototype verification code is in use. "
            "Replace it before a real deployment."
        )
    if not settings.ALLOW_PUBLIC_REGISTRATION:
        raise ForbiddenError("Public registration is disabled. Ask an administrator for an account.")
    if data.role == Role.ADMIN:
        raise ForbiddenError(ADMIN_REGISTRATION_MESSAGE)
    if data.role == Role.QUALITY_MANAGER and not settings.ALLOW_PUBLIC_MANAGER_REGISTRATION:
        raise ForbiddenError(MANAGER_APPROVAL_MESSAGE)
    if data.role not in public_registration_roles():
        raise ForbiddenError("That role cannot be requested during registration.")
    if get_user_by_email(db, data.email) is not None:
        raise ConflictError("An account with this email already exists.")

    supplier_id = None
    company_name = data.company_name or None
    if data.role == Role.SUPPLIER_USER:
        if data.supplier_id is None:
            raise BadRequestError("A supplier user must be linked to a supplier (supplierId).")
        supplier = db.get(Supplier, data.supplier_id)
        if supplier is None or supplier.status != SupplierStatus.ACTIVE.value:
            raise BadRequestError("The selected supplier is not available for registration.")
        supplier_id = supplier.id
        if not company_name:
            company_name = supplier.company_name

    user = User(
        full_name=data.full_name,
        email=data.email,
        password_hash=hash_password(data.password),
        role=data.role.value,
        company_name=company_name,
        phone=data.phone or None,
        supplier_id=supplier_id,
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
