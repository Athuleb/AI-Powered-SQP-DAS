"""Local-disk storage for development (and single-server deployments)."""

import hashlib
import os
import re
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO

from app.services.storage.base import (
    CHUNK_SIZE,
    FileTooLargeError,
    StorageError,
    StorageObjectNotFound,
    StorageService,
    StoredObject,
)

# Keys are server-generated: lowercase letters, digits, "-", "_", "." and "/" only.
_SAFE_KEY = re.compile(r"^[a-z0-9][a-z0-9._/-]*$")


class LocalStorageService(StorageService):
    provider = "local"

    def __init__(self, root: Path):
        self.root = Path(root).resolve()
        self.temp_dir = self.root / "temp"
        self.root.mkdir(mode=0o750, parents=True, exist_ok=True)
        self.temp_dir.mkdir(mode=0o750, exist_ok=True)

    # --- key -> path ---------------------------------------------------------------

    def _path(self, key: str) -> Path:
        """Map a key to a file inside the storage root, refusing anything that could escape it."""
        if not isinstance(key, str) or not _SAFE_KEY.match(key) or ".." in key or "//" in key:
            raise StorageError("Invalid storage key.")
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root) or path.is_relative_to(self.temp_dir):
            raise StorageError("Invalid storage key.")
        return path

    # --- operations ----------------------------------------------------------------

    def save(self, key: str, stream: BinaryIO, *, max_bytes: int | None = None) -> StoredObject:
        target = self._path(key)
        if target.exists():
            raise StorageError("Refusing to overwrite an existing stored file.")
        target.parent.mkdir(mode=0o750, parents=True, exist_ok=True)

        # Write to a temp file first so readers never see a half-written document.
        temp_path = self.temp_dir / f"{uuid.uuid4().hex}.part"
        digest = hashlib.sha256()
        size = 0
        try:
            with open(temp_path, "xb") as out:
                while chunk := stream.read(CHUNK_SIZE):
                    size += len(chunk)
                    if max_bytes is not None and size > max_bytes:
                        raise FileTooLargeError(max_bytes)
                    digest.update(chunk)
                    out.write(chunk)
            os.chmod(temp_path, 0o640)
            os.replace(temp_path, target)
        except FileTooLargeError:
            temp_path.unlink(missing_ok=True)
            raise
        except OSError as exc:
            temp_path.unlink(missing_ok=True)
            raise StorageError("The file could not be stored.") from exc
        return StoredObject(key=key, size=size, sha256=digest.hexdigest())

    def get(self, key: str) -> BinaryIO:
        path = self._path(key)
        try:
            return open(path, "rb")
        except FileNotFoundError as exc:
            raise StorageObjectNotFound("The stored file is missing.") from exc
        except OSError as exc:
            raise StorageError("The stored file could not be read.") from exc

    def exists(self, key: str) -> bool:
        return self._path(key).is_file()

    def delete(self, key: str) -> None:
        try:
            self._path(key).unlink(missing_ok=True)
        except OSError as exc:
            raise StorageError("The stored file could not be removed.") from exc

    @contextmanager
    def materialize(self, key: str) -> Iterator[Path]:
        path = self._path(key)
        if not path.is_file():
            raise StorageObjectNotFound("The stored file is missing.")
        yield path
