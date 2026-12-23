from functools import lru_cache

from app.core.config import settings
from app.services.storage.base import StorageError, StorageService
from app.services.storage.local import LocalStorageService


@lru_cache
def get_storage() -> StorageService:
    """The configured storage provider (STORAGE_PROVIDER), created once per process.

    Register future providers here, e.g. ``"s3": lambda: S3StorageService(settings...)``.
    """
    provider = settings.STORAGE_PROVIDER
    if provider == "local":
        return LocalStorageService(settings.storage_root)
    raise StorageError(f"Unsupported STORAGE_PROVIDER '{provider}'.")


def reset_storage_cache() -> None:
    get_storage.cache_clear()
