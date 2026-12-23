from pydantic import Field, field_validator, model_validator

from app.core.config import settings
from app.core.security import constant_time_equals
from app.models.enums import Role
from app.schemas.base import CamelModel
from app.schemas.types import Email, Password, text
from app.schemas.user import UserOut


class RegisterRequest(CamelModel):
    """Public self-registration.

    The role is validated again in the service. Admin is never accepted, and
    Quality Manager is accepted only when public manager registration is enabled.
    """

    full_name: text(120, required=True)
    email: Email
    password: Password
    confirm_password: str = Field(min_length=1, max_length=256)
    role: Role
    verification_code: text(32, required=True)
    company_name: text(160) | None = None
    phone: text(40) | None = None
    supplier_id: int | None = None

    @field_validator("confirm_password")
    @classmethod
    def confirmation_matches(cls, value: str, info) -> str:
        password = info.data.get("password")
        if password is not None and value != password:
            raise ValueError("Confirmation does not match the password.")
        return value

    @field_validator("verification_code")
    @classmethod
    def verification_code_matches(cls, value: str) -> str:
        # The expected code stays in server configuration and is never echoed.
        if not constant_time_equals(value, settings.PROTOTYPE_VERIFICATION_CODE):
            raise ValueError("The prototype verification code is incorrect.")
        return value

    @model_validator(mode="after")
    def supplier_link_matches_role(self) -> "RegisterRequest":
        if self.role == Role.SUPPLIER_USER and self.supplier_id is None:
            raise ValueError("A supplier user must be linked to a supplier (supplierId).")
        if self.role != Role.SUPPLIER_USER and self.supplier_id is not None:
            raise ValueError("Only supplier users can be linked to a supplier.")
        return self


class LoginRequest(CamelModel):
    email: Email
    # Not strength-validated on login: existing passwords must always be accepted for checking.
    password: str = Field(min_length=1, max_length=256)


class TokenResponse(CamelModel):
    """OAuth2-style token envelope.

    `access_token` / `token_type` keep their standard snake_case names (they are
    what OAuth2 clients and Swagger expect) so aliases are disabled for them.
    """

    access_token: str = Field(alias="access_token")
    token_type: str = Field(default="bearer", alias="token_type")
    expires_in: int = Field(alias="expires_in", description="Lifetime in seconds")
    user: UserOut


class RegistrationSupplierOut(CamelModel):
    """A supplier a new account may attach to. No contact details."""

    id: int
    name: str
    supplier_code: str


class RegistrationOptionsOut(CamelModel):
    """Public registration rules. Does not include the verification code."""

    registration_enabled: bool
    roles: list[Role]
    manager_requires_approval: bool
    suppliers: list[RegistrationSupplierOut]
    notice: str
