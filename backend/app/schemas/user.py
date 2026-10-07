from datetime import datetime
from typing import ClassVar

from pydantic import model_validator

from app.models.enums import Role
from app.schemas.base import CamelModel, PartialUpdateModel
from app.schemas.types import Email, Password, text


class UserOut(CamelModel):
    """Public view of a user. Never includes the password hash."""

    id: int
    full_name: str
    email: str
    role: Role
    company_name: str | None = None
    phone: str | None = None
    is_active: bool
    supplier_id: int | None = None
    supplier_name: str | None = None
    created_at: datetime
    updated_at: datetime
    last_login: datetime | None = None


class UserRef(CamelModel):
    """Minimal user reference, e.g. for the "assign engineer" picker."""

    id: int
    full_name: str
    role: Role


class UserCreate(CamelModel):
    full_name: text(120, required=True)
    email: Email
    password: Password
    role: Role
    company_name: text(160) | None = None
    phone: text(40) | None = None
    supplier_id: int | None = None
    is_active: bool = True

    @model_validator(mode="after")
    def supplier_matches_role(self) -> "UserCreate":
        _check_supplier_link(self.role, self.supplier_id)
        return self


class UserUpdate(PartialUpdateModel):
    """Partial update; omitted fields are left unchanged."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"full_name", "email", "password", "role"})

    full_name: text(120, required=True) | None = None
    email: Email | None = None
    password: Password | None = None
    role: Role | None = None
    company_name: text(160) | None = None
    phone: text(40) | None = None
    supplier_id: int | None = None


class UserStatusUpdate(CamelModel):
    is_active: bool


def _check_supplier_link(role: Role, supplier_id: int | None) -> None:
    if role == Role.SUPPLIER_USER and supplier_id is None:
        raise ValueError("A supplier user must be linked to a supplier (supplierId).")
    if role != Role.SUPPLIER_USER and supplier_id is not None:
        raise ValueError("Only supplier users can be linked to a supplier.")
