"""Storage key generation. Keys never contain anything the user typed."""

import uuid
from datetime import UTC, datetime


def generate_storage_key(extension: str, *, now: datetime | None = None) -> str:
    """`documents/<year>/<month>/<random uuid>.<ext>` - the extension must already be validated."""
    now = now or datetime.now(UTC)
    ext = extension.lower().lstrip(".")
    return f"documents/{now:%Y}/{now:%m}/{uuid.uuid4()}.{ext}"
