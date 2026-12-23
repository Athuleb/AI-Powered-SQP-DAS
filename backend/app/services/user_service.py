from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import BadRequestError, ConflictError, NotFoundError
from app.core.security import hash_password
from app.models.enums import Role
from app.models.supplier import Supplier
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate, _check_supplier_link
from app.services.query_utils import like_pattern


def list_users(
    db: Session,
    *,
    search: str | None = None,
    role: Role | None = None,
    is_active: bool | None = None,
) -> list[User]:
    stmt = select(User).options(joinedload(User.supplier)).order_by(User.full_name, User.id)
    if search and search.strip():
        pattern = like_pattern(search)
        stmt = stmt.where(
            or_(
                User.full_name.ilike(pattern, escape="\\"),
                User.email.ilike(pattern, escape="\\"),
                User.company_name.ilike(pattern, escape="\\"),
            )
        )
    if role is not None:
        stmt = stmt.where(User.role == role.value)
    if is_active is not None:
        stmt = stmt.where(User.is_active == is_active)
    return list(db.scalars(stmt).all())


def get_user(db: Session, user_id: int) -> User:
    user = db.scalars(
        select(User)
        .options(joinedload(User.supplier))
        .where(User.id == user_id)
        .execution_options(populate_existing=True)  # reflect a just-changed supplier link
    ).first()
    if user is None:
        raise NotFoundError("User not found.")
    return user


def list_assignable_engineers(db: Session) -> list[User]:
    """Active quality engineers: the people an issue can be assigned to."""
    stmt = (
        select(User)
        .where(User.role == Role.QUALITY_ENGINEER.value, User.is_active.is_(True))
        .order_by(User.full_name, User.id)
    )
    return list(db.scalars(stmt).all())


def _ensure_supplier_exists(db: Session, supplier_id: int | None) -> None:
    if supplier_id is not None and db.get(Supplier, supplier_id) is None:
        raise BadRequestError("The selected supplier does not exist.")


def _ensure_email_free(db: Session, email: str, *, except_user_id: int | None = None) -> None:
    existing = db.scalars(select(User).where(User.email == email)).first()
    if existing is not None and existing.id != except_user_id:
        raise ConflictError("A user with this email already exists.")


def create_user(db: Session, data: UserCreate) -> User:
    _ensure_email_free(db, data.email)
    _ensure_supplier_exists(db, data.supplier_id)
    user = User(
        full_name=data.full_name,
        email=data.email,
        password_hash=hash_password(data.password),
        role=data.role.value,
        company_name=data.company_name or None,
        phone=data.phone or None,
        supplier_id=data.supplier_id,
        is_active=data.is_active,
    )
    db.add(user)
    db.commit()
    return get_user(db, user.id)


def update_user(db: Session, user_id: int, data: UserUpdate, actor: User) -> User:
    user = get_user(db, user_id)
    changes = data.changes()

    new_role = changes.get("role", Role(user.role))
    if "role" in changes and new_role != Role(user.role):
        if user.id == actor.id:
            raise BadRequestError("You cannot change your own role.")
        # A role change decides whether a supplier link is needed; drop a stale link.
        if new_role != Role.SUPPLIER_USER and "supplier_id" not in changes:
            changes["supplier_id"] = None
    if "role" in changes or "supplier_id" in changes:
        # Not checked for unrelated edits: an older unlinked supplier user can
        # still have a phone or name change before an admin links them.
        try:
            _check_supplier_link(new_role, changes.get("supplier_id", user.supplier_id))
        except ValueError as exc:
            raise BadRequestError(str(exc)) from exc
    if "supplier_id" in changes:
        _ensure_supplier_exists(db, changes["supplier_id"])

    if "email" in changes:
        _ensure_email_free(db, changes["email"], except_user_id=user.id)

    for field, value in changes.items():
        if field == "password":
            user.password_hash = hash_password(value)
        elif field == "role":
            user.role = value.value
        elif isinstance(value, str) and value == "" and field in {"company_name", "phone"}:
            setattr(user, field, None)
        else:
            setattr(user, field, value)
    db.commit()
    return get_user(db, user.id)


def set_user_status(db: Session, user_id: int, is_active: bool, actor: User) -> User:
    user = get_user(db, user_id)
    if user.id == actor.id and not is_active:
        raise BadRequestError("You cannot deactivate your own account.")
    user.is_active = is_active
    db.commit()
    return get_user(db, user.id)
