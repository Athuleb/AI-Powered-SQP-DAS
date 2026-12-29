import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401  (registers ORM models on Base.metadata)
from app.api.router import api_router
from app.core.config import settings
from app.core.errors import register_error_handlers
from app.database.connection import check_database_connection
from app.services.documents.processing import get_processing_service
from app.services.documents.processors import get_ocr_processor

logger = logging.getLogger("uvicorn.error")
if settings.DEBUG:
    logging.getLogger("app").setLevel(logging.DEBUG)


@asynccontextmanager
async def lifespan(_: FastAPI):
    # The schema is managed by Alembic (`alembic upgrade head`) and demo data by
    # `python -m app.seed`; the API itself never creates, alters or seeds tables.
    # It still starts when PostgreSQL is down so /api/health can report "degraded".
    if check_database_connection():
        logger.info("PostgreSQL connected.")
        # Document jobs run inside this process, so any still "processing" belong to a previous run.
        get_processing_service().recover_interrupted_jobs()
    else:
        logger.error("Could not connect to PostgreSQL. Check DATABASE_URL in backend/.env.")
    if settings.OCR_ENABLED and settings.OCR_WARMUP:
        threading.Thread(target=get_ocr_processor().warm_up, name="ocr-warmup", daemon=True).start()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "REST API for the AI-Powered Supplier Quality Response and Document Automation System.\n\n"
        "**Authenticate:** call `POST /api/auth/login`, or press **Authorize** and sign in with your "
        "e-mail as the username. All endpoints except `/api/health`, `/api/auth/login`, "
        "`/api/auth/register` and `/api/auth/registration-options` require a Bearer token."
    ),
    # Never pass debug=True: Starlette would then return full Python tracebacks to clients.
    lifespan=lifespan,
)

register_error_handlers(app)

# Multipart overhead (boundaries, form fields) on top of the file itself.
_UPLOAD_OVERHEAD_BYTES = 64 * 1024


@app.middleware("http")
async def reject_oversized_uploads(request: Request, call_next):
    """Refuse an upload whose declared size is over the limit before reading its body.

    The exact limit is enforced again while streaming to storage, which also covers
    clients that do not send a Content-Length.
    """
    if request.method == "POST" and request.url.path.endswith("/documents/upload"):
        declared = request.headers.get("content-length", "")
        if declared.isdigit() and int(declared) > settings.max_upload_bytes + _UPLOAD_OVERHEAD_BYTES:
            return JSONResponse(
                status_code=413,
                content={"detail": f"The file is larger than the {settings.MAX_UPLOAD_SIZE_MB} MB upload limit."},
            )
    return await call_next(request)


# Always on: Expo Web is a browser origin and must be allowed to read API responses.
# Native Android requests are unchanged. LAN Expo Web pages use port 8081.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1|10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[0-1])(?:\.\d{1,3}){2}):8081",
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_PREFIX)
