import importlib.util

from fastapi import APIRouter

from app.core.config import settings
from app.database.connection import check_database_connection
from app.schemas.health import HealthOut
from app.services.storage import StorageError, get_storage

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthOut, summary="API and database health check")
def health_check() -> HealthOut:
    database_ok = check_database_connection()
    try:
        storage_ok = get_storage().exists("documents/.health") is False  # a cheap read-only probe
    except (StorageError, OSError):
        storage_ok = False
    if not settings.OCR_ENABLED:
        ocr = "disabled"
    else:
        ocr = "available" if importlib.util.find_spec("paddleocr") else "unavailable"
    return HealthOut(
        status="ok" if database_ok else "degraded",
        service=settings.APP_NAME,
        version=settings.APP_VERSION,
        database="connected" if database_ok else "disconnected",
        storage="ready" if storage_ok else "unavailable",
        ocr=ocr,
    )
