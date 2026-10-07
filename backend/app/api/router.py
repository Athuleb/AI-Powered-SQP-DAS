from fastapi import APIRouter

from app.api.routes import auth, dashboard, documents, health, quality_issues, suppliers, users

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(suppliers.router)
api_router.include_router(quality_issues.router)
api_router.include_router(dashboard.router)
api_router.include_router(documents.router)
