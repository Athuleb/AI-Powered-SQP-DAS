from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.database.connection import get_db
from app.models.enums import Role
from app.models.user import User
from app.schemas.user import UserCreate, UserOut, UserStatusUpdate, UserUpdate
from app.services import user_service

router = APIRouter(
    prefix="/users",
    tags=["Users"],
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Admin role required"},
    },
)


@router.get("", response_model=list[UserOut], summary="List users (admin)")
def list_users(
    search: str | None = Query(None, max_length=100, description="Name, e-mail or company"),
    role: Role | None = None,
    is_active: bool | None = None,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return user_service.list_users(db, search=search, role=role, is_active=is_active)


@router.post(
    "",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a user with any role (admin)",
    responses={409: {"description": "E-mail already in use"}},
)
def create_user(payload: UserCreate, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    return user_service.create_user(db, payload)


@router.get(
    "/{user_id}",
    response_model=UserOut,
    summary="Get a user (admin)",
    responses={404: {"description": "User not found"}},
)
def get_user(user_id: int, _: User = Depends(require_admin), db: Session = Depends(get_db)):
    return user_service.get_user(db, user_id)


@router.put(
    "/{user_id}",
    response_model=UserOut,
    summary="Update a user (admin)",
    description="Partial update: only the fields sent are changed. A `password` is re-hashed.",
    responses={404: {"description": "User not found"}, 409: {"description": "E-mail already in use"}},
)
def update_user(
    user_id: int,
    payload: UserUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return user_service.update_user(db, user_id, payload, admin)


@router.patch(
    "/{user_id}/status",
    response_model=UserOut,
    summary="Activate or deactivate a user (admin)",
    responses={404: {"description": "User not found"}},
)
def update_user_status(
    user_id: int,
    payload: UserStatusUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return user_service.set_user_status(db, user_id, payload.is_active, admin)
