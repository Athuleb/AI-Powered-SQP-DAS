"""Test fixtures.

Tests run against a real PostgreSQL database (so SQL, constraints and the
Alembic migration are exercised) named `<your database>_test`, which is created
and rebuilt automatically. Override with TEST_DATABASE_URL. The configured
development database is never touched.
"""

import os
import re
import shutil
import tempfile
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url


def _dev_database_url() -> str:
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    env_file = Path(__file__).resolve().parent.parent / ".env"
    if env_file.exists():
        match = re.search(r"^DATABASE_URL=(.+)$", env_file.read_text(), flags=re.M)
        if match:
            return match.group(1).strip()
    raise RuntimeError("Set DATABASE_URL (backend/.env) or TEST_DATABASE_URL to run the tests.")


def _test_database_url() -> str:
    explicit = os.environ.get("TEST_DATABASE_URL")
    if explicit:
        return explicit
    url = make_url(_dev_database_url())
    return url.set(database=f"{url.database}_test").render_as_string(hide_password=False)


TEST_DATABASE_URL = _test_database_url()
_test_url = make_url(TEST_DATABASE_URL)
assert _test_url.database.endswith("_test"), "Refusing to run tests against a non-test database."

# Uploaded test files go to a throw-away directory, never to the real storage folder.
TEST_STORAGE_DIR = Path(tempfile.mkdtemp(prefix="sqai-test-storage-"))

# Must be set before the application is imported (settings are read at import time).
os.environ.update(
    {
        "DATABASE_URL": TEST_DATABASE_URL,
        "SECRET_KEY": "test-secret-key-0123456789abcdef0123456789abcdef",
        "ALGORITHM": "HS256",
        "ACCESS_TOKEN_EXPIRE_MINUTES": "60",
        "BCRYPT_ROUNDS": "4",  # fast hashing for tests
        "ENVIRONMENT": "test",
        "ALLOW_PUBLIC_REGISTRATION": "true",
        "STORAGE_PROVIDER": "local",
        "STORAGE_PATH": str(TEST_STORAGE_DIR),
        "MAX_UPLOAD_SIZE_MB": "2",  # small, so the "file too large" test stays fast
        "OCR_ENABLED": "true",
    }
)

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database.connection import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402


def _ensure_test_database() -> None:
    admin_url = _test_url.set(database="postgres").render_as_string(hide_password=False)
    admin_engine = create_engine(admin_url.replace("postgresql://", "postgresql+psycopg://", 1), isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as conn:
        exists = conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": _test_url.database})
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{_test_url.database}"'))
    admin_engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def database():
    """Build the schema from scratch with the real migrations."""
    _ensure_test_database()
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))
    config = Config(str(Path(__file__).resolve().parent.parent / "alembic.ini"))
    command.upgrade(config, "head")
    yield
    engine.dispose()
    shutil.rmtree(TEST_STORAGE_DIR, ignore_errors=True)


@pytest.fixture(autouse=True)
def clean_tables(database):
    yield
    with engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE document_extractions, documents, quality_issues, users, suppliers "
                "RESTART IDENTITY CASCADE"
            )
        )
        conn.execute(text("ALTER SEQUENCE issue_number_seq RESTART WITH 1"))
        conn.execute(text("ALTER SEQUENCE document_number_seq RESTART WITH 1"))
    # Remove the files uploaded by the test (the rows were just deleted).
    documents_dir = TEST_STORAGE_DIR / "documents"
    if documents_dir.exists():
        shutil.rmtree(documents_dir, ignore_errors=True)


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


@pytest.fixture
def client():
    return TestClient(app)
