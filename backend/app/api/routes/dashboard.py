from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.schemas.dashboard import DashboardOut
from app.services import dashboard_service

router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"],
    responses={401: {"description": "Not authenticated"}},
)


@router.get(
    "",
    response_model=DashboardOut,
    summary="Dashboard statistics and recent issues",
    description="Counters are computed from the database; supplier users get their own supplier's numbers.",
)
def read_dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return dashboard_service.get_dashboard(db, user)
