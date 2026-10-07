from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserOut
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])

ERROR_RESPONSES = {
    401: {"description": "Incorrect e-mail or password"},
    403: {"description": "Account deactivated"},
}


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new account",
    description=(
        "Self-registration always creates a **SUPPLIER_USER with no supplier link**, which can "
        "see no business data until an administrator links or re-roles the account. Requesting "
        "any other role returns 403."
    ),
    responses={
        403: {"description": "Privileged role requested, or registration disabled"},
        409: {"description": "E-mail already registered"},
    },
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> User:
    return auth_service.register_user(db, payload)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Sign in with e-mail and password (JSON)",
    responses=ERROR_RESPONSES,
)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = auth_service.authenticate(db, payload.email, payload.password)
    return auth_service.build_token_response(user)


@router.post(
    "/token",
    response_model=TokenResponse,
    summary="OAuth2 password flow (used by Swagger's Authorize button)",
    description="Form-encoded variant of `/auth/login`. Put your e-mail in the `username` field.",
    responses=ERROR_RESPONSES,
)
def login_for_swagger(
    form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
) -> TokenResponse:
    user = auth_service.authenticate(db, form.username.strip().lower(), form.password)
    return auth_service.build_token_response(user)


@router.get(
    "/me",
    response_model=UserOut,
    summary="Current user",
    responses={401: {"description": "Missing, invalid or expired token"}},
)
def read_current_user(current_user: User = Depends(get_current_user)) -> User:
    return current_user
