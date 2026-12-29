from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

SECRET_KEY_PLACEHOLDER_PREFIX = "replace_with"
SUPPORTED_JWT_ALGORITHMS = {"HS256", "HS384", "HS512"}
SUPPORTED_STORAGE_PROVIDERS = {"local"}  # "s3" / "minio" plug in via app/services/storage/factory.py
BACKEND_DIR = Path(__file__).resolve().parents[2]
# College-prototype default. Replace this before any real deployment; production
# registration is refused while this exact value is still configured.
DEFAULT_PROTOTYPE_VERIFICATION_CODE = "34567"
PROTOTYPE_VERIFICATION_NOTICE = "Prototype verification only — no email or SMS is sent."


class Settings(BaseSettings):
    """Application settings, loaded from environment variables / `backend/.env`."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "Supplier Quality AI API"
    APP_VERSION: str = "0.3.0"
    DEBUG: bool = False  # verbose server-side logging only; never exposes errors to clients
    # "development" | "test" | "production". Production disables demo seeding.
    ENVIRONMENT: str = "development"
    API_PREFIX: str = "/api"

    # Required: no default so credentials are never hardcoded in source.
    DATABASE_URL: str

    # --- JWT ---------------------------------------------------------------
    # Required, no default. Generate one with: openssl rand -hex 32
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # --- Passwords ---------------------------------------------------------
    BCRYPT_ROUNDS: int = 12

    # --- Registration ------------------------------------------------------
    # Set to false to disable POST /api/auth/register entirely.
    ALLOW_PUBLIC_REGISTRATION: bool = True
    # Quality Manager self-registration stays off unless the project owner turns
    # this on in development. Admin registration is never public.
    ALLOW_PUBLIC_MANAGER_REGISTRATION: bool = False
    # Fixed prototype code checked only on the server. Not an email or SMS OTP.
    PROTOTYPE_VERIFICATION_CODE: str = DEFAULT_PROTOTYPE_VERIFICATION_CODE
    # Required by `python -m app.bootstrap_admin`. Empty disables that command.
    # Development only; the command refuses to run when ENVIRONMENT=production.
    INITIAL_ADMIN_SECRET: str = ""

    CORS_ORIGINS: str = ""

    # --- Documents (Phase 3) -----------------------------------------------
    MAX_UPLOAD_SIZE_MB: int = 25
    STORAGE_PROVIDER: str = "local"
    # Root directory of the local provider. Relative paths are resolved against
    # backend/ (not the working directory) so the location never depends on where
    # uvicorn was started. Keep it outside app/ and out of Git.
    STORAGE_PATH: str = "./storage"
    # Placeholders for the future S3-compatible provider; unused when STORAGE_PROVIDER=local.
    S3_ENDPOINT: str = ""
    S3_BUCKET: str = ""
    S3_ACCESS_KEY: str = ""
    S3_SECRET_KEY: str = ""

    OCR_ENABLED: bool = True
    # Load the OCR models in the background at start-up so the first scan is not slow.
    OCR_WARMUP: bool = False
    # A PDF page with fewer non-whitespace characters than this is treated as scanned.
    OCR_MIN_CHARS_PER_PAGE: int = 25
    # At most this many pages of one PDF are OCR'd (the rest are skipped with a warning).
    OCR_MAX_PDF_PAGES: int = 25
    OCR_RENDER_DPI: int = 200
    # PaddleOCR models (downloaded once into ~/.paddlex). Mobile models are fast on CPU;
    # change both for another language, e.g. "latin_PP-OCRv5_mobile_rec".
    OCR_DET_MODEL: str = "PP-OCRv5_mobile_det"
    OCR_REC_MODEL: str = "en_PP-OCRv5_mobile_rec"
    # Extraction limits keep one huge file from exhausting memory or the database.
    EXTRACT_MAX_PDF_PAGES: int = 500
    EXTRACT_MAX_ROWS_PER_SHEET: int = 5000
    EXTRACT_MAX_TEXT_CHARS: int = 2_000_000
    # Uncompressed size cap for .xlsx / .docx archives (zip-bomb protection).
    MAX_ARCHIVE_UNCOMPRESSED_MB: int = 250

    # Retained so older .env files still load. The seed command no longer creates
    # demo user accounts; `python -m app.reset_demo_users --confirm` deletes them.
    SEED_USER_PASSWORD: str = "ChangeMe@123"

    @field_validator("DATABASE_URL")
    @classmethod
    def use_psycopg_driver(cls, value: str) -> str:
        """Accept the standard `postgresql://` URL and select the psycopg 3 driver."""
        if value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+psycopg://", 1)
        return value

    @field_validator("SECRET_KEY")
    @classmethod
    def secret_key_is_strong(cls, value: str) -> str:
        if value.lower().startswith(SECRET_KEY_PLACEHOLDER_PREFIX):
            raise ValueError("SECRET_KEY is still the placeholder. Generate one: openssl rand -hex 32")
        if len(value) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters. Generate one: openssl rand -hex 32")
        return value

    @field_validator("ALGORITHM")
    @classmethod
    def algorithm_is_supported(cls, value: str) -> str:
        if value not in SUPPORTED_JWT_ALGORITHMS:
            raise ValueError(f"ALGORITHM must be one of {sorted(SUPPORTED_JWT_ALGORITHMS)}")
        return value

    @field_validator("ACCESS_TOKEN_EXPIRE_MINUTES")
    @classmethod
    def expiry_is_positive(cls, value: int) -> int:
        if value < 1:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES must be at least 1")
        return value

    @field_validator("PROTOTYPE_VERIFICATION_CODE")
    @classmethod
    def verification_code_is_set(cls, value: str) -> str:
        value = value.strip()
        if not 4 <= len(value) <= 32:
            raise ValueError("PROTOTYPE_VERIFICATION_CODE must be 4 to 32 characters.")
        return value

    @field_validator("BCRYPT_ROUNDS")
    @classmethod
    def bcrypt_rounds_in_range(cls, value: int) -> int:
        if not 4 <= value <= 16:
            raise ValueError("BCRYPT_ROUNDS must be between 4 and 16")
        return value

    @field_validator("MAX_UPLOAD_SIZE_MB")
    @classmethod
    def upload_limit_is_positive(cls, value: int) -> int:
        if not 1 <= value <= 1024:
            raise ValueError("MAX_UPLOAD_SIZE_MB must be between 1 and 1024")
        return value

    @field_validator("STORAGE_PROVIDER")
    @classmethod
    def storage_provider_is_supported(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in SUPPORTED_STORAGE_PROVIDERS:
            raise ValueError(f"STORAGE_PROVIDER must be one of {sorted(SUPPORTED_STORAGE_PROVIDERS)}")
        return value

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def max_archive_uncompressed_bytes(self) -> int:
        return self.MAX_ARCHIVE_UNCOMPRESSED_MB * 1024 * 1024

    @property
    def storage_root(self) -> Path:
        path = Path(self.STORAGE_PATH).expanduser()
        return (path if path.is_absolute() else BACKEND_DIR / path).resolve()

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"

    @property
    def cors_origins_list(self) -> list[str]:
        # Expo Web runs in the browser, usually at http://localhost:8081.
        # Native Android does not use CORS. These origins are always allowed so
        # a stopped local API can fall back to this server from Expo Web.
        origins: list[str] = []
        configured = [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]
        for origin in (*configured, "http://localhost:8081", "http://127.0.0.1:8081"):
            if origin not in origins:
                origins.append(origin)
        return origins


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
