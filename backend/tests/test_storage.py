import io

import pytest

from app.services.storage import FileTooLargeError, StorageError, StorageObjectNotFound
from app.services.storage.keys import generate_storage_key
from app.services.storage.local import LocalStorageService


@pytest.fixture
def storage(tmp_path):
    return LocalStorageService(tmp_path / "root")


def test_save_get_exists_delete_roundtrip(storage):
    stored = storage.save("documents/2026/10/a.pdf", io.BytesIO(b"hello"))
    assert stored.size == 5
    assert len(stored.sha256) == 64
    assert storage.exists("documents/2026/10/a.pdf")
    with storage.get("documents/2026/10/a.pdf") as handle:
        assert handle.read() == b"hello"
    assert b"".join(storage.iter_chunks("documents/2026/10/a.pdf")) == b"hello"
    storage.delete("documents/2026/10/a.pdf")
    assert not storage.exists("documents/2026/10/a.pdf")
    storage.delete("documents/2026/10/a.pdf")  # deleting twice is fine


def test_materialize_yields_a_real_path(storage):
    storage.save("documents/x.bin", io.BytesIO(b"abc"))
    with storage.materialize("documents/x.bin") as path:
        assert path.read_bytes() == b"abc"


def test_missing_object_raises(storage):
    with pytest.raises(StorageObjectNotFound):
        storage.get("documents/nope.pdf")


@pytest.mark.parametrize(
    "key",
    ["../evil.pdf", "documents/../../evil.pdf", "/etc/passwd", "documents//a.pdf", "temp/a.part",
     "Documents/UPPER.pdf", "documents/a b.pdf", "", "..", "documents/a\x00.pdf"],
)
def test_unsafe_keys_are_rejected(storage, key):
    with pytest.raises(StorageError):
        storage.save(key, io.BytesIO(b"x"))
    with pytest.raises(StorageError):
        storage.exists(key)


def test_never_overwrites(storage):
    storage.save("documents/a.pdf", io.BytesIO(b"one"))
    with pytest.raises(StorageError):
        storage.save("documents/a.pdf", io.BytesIO(b"two"))
    with storage.get("documents/a.pdf") as handle:
        assert handle.read() == b"one"


def test_size_limit_aborts_and_leaves_nothing(storage):
    with pytest.raises(FileTooLargeError):
        storage.save("documents/big.pdf", io.BytesIO(b"x" * 1000), max_bytes=10)
    assert not storage.exists("documents/big.pdf")
    assert list(storage.temp_dir.iterdir()) == []


def test_generated_keys_contain_no_user_input():
    key = generate_storage_key(".PDF")
    assert key.startswith("documents/") and key.endswith(".pdf")
    assert generate_storage_key("pdf") != key
