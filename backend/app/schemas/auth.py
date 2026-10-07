from pydantic import Field

from app.models.enums import Role
from app.schemas.base import CamelModel
from app.schemas.types import Email, Password, text
from app.schemas.user import UserOut


class RegisterRequest(CamelModel):
    """Public self-registration.

    `role` is accepted only so that attempts to self-assign a privileged role
    are rejected loudly (403) instead of being silently ignored.
    """

    full_name: text(120, required=True)
    email: Email
    password: Password
    company_name: text(160) | None = None
    phone: text(40) | None = None
    role: Role | None = None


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
