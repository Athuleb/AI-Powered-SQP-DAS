"""Upload endpoint: accepted types, rejections, size limit, storage safety."""

import io
import zipfile
from pathlib import Path

import pytest

from app.core.config import settings
from app.models.document import Document
from app.models.enums import Role
from app.services.storage import get_storage
from app.tools import sample_documents as samples
from tests.doc_helpers import install_fake_ocr, upload, upload_ok
from tests.factories import auth, make_user


@pytest.fixture(autouse=True)
def fake_ocr():
    from app.services.documents.processors import set_ocr_processor

    engine = install_fake_ocr()
    yield engine
    set_ocr_processor(None)


@pytest.fixture
def admin(db):
    return make_user(db, Role.ADMIN)


@pytest.mark.parametrize(
    "name, builder, mime, file_type",
    [
        ("report.pdf", samples.make_text_pdf, "application/pdf", "PDF"),
        ("results.xlsx", samples.make_xlsx, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "EXCEL"),
        ("results.xls", samples.make_xls, "application/vnd.ms-excel", "EXCEL"),
        ("response.docx", samples.make_docx, "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "WORD"),
        ("photo.png", samples.make_png, "image/png", "IMAGE"),
        ("photo.jpg", samples.make_jpeg, "image/jpeg", "IMAGE"),
        ("photo.jpeg", samples.make_jpeg, None, "IMAGE"),
        ("data.csv", samples.make_csv, "text/csv", "CSV"),
    ],
)
def test_valid_files_are_accepted_stored_and_processed(client, db, admin, name, builder, mime, file_type):
    data = builder()
    created = upload_ok(client, admin, name, data, mime=mime)
    assert created["documentNumber"] == "DOC-000001"
    assert created["fileType"] == file_type
    assert created["fileSize"] == len(data)
    assert created["processingStatus"] == "PENDING"  # processing happens after the response
    assert created["status"] == "ACTIVE"
    assert created["uploadedByName"] == admin.full_name

    detail = client.get(f"/api/documents/{created['id']}", headers=auth(admin)).json()
    assert detail["processingStatus"] == "COMPLETED", detail  # background job finished
    assert detail["processedAt"] is not None

    row = db.get(Document, created["id"])
    with get_storage().get(row.storage_key) as handle:
        assert handle.read() == data  # the original bytes are stored untouched
    assert row.checksum_sha256 and len(row.checksum_sha256) == 64


def test_document_numbers_are_sequential_and_unique(client, db, admin):
    numbers = [upload_ok(client, admin, f"r{i}.csv", samples.make_csv())["documentNumber"] for i in range(3)]
    assert numbers == ["DOC-000001", "DOC-000002", "DOC-000003"]


def test_unauthenticated_upload_is_rejected(client):
    response = client.post("/api/documents/upload", files={"file": ("a.pdf", io.BytesIO(samples.make_text_pdf()))})
    assert response.status_code == 401


def test_missing_file_is_a_validation_error(client, admin):
    response = client.post("/api/documents/upload", data={"description": "x"}, headers=auth(admin))
    assert response.status_code == 422
    assert response.json()["errors"][0]["field"] == "file"


@pytest.mark.parametrize("name", ["tool.exe", "script.sh", "app.apk", "disk.dmg", "notes.txt", "macro.xlsm", "noext"])
def test_invalid_extensions_are_rejected_with_415(client, db, admin, name):
    response = upload(client, admin, name, b"%PDF-1.7 not really")
    assert response.status_code == 415
    assert db.query(Document).count() == 0  # nothing registered...
    assert not list((Path(settings.storage_root) / "documents").rglob("*.*"))  # ...and nothing stored


def test_invalid_mime_type_is_rejected(client, admin):
    response = upload(client, admin, "report.pdf", samples.make_text_pdf(), mime="text/html")
    assert response.status_code == 415
    assert "does not match" in response.json()["detail"]


def test_renamed_executable_is_rejected(client, admin):
    response = upload(client, admin, "report.pdf", b"MZ\x90\x00\x03 pretend windows executable", mime="application/pdf")
    assert response.status_code == 415


def test_content_must_match_extension(client, admin):
    assert upload(client, admin, "photo.jpg", samples.make_png(), mime="image/jpeg").status_code == 415
    assert upload(client, admin, "sheet.xlsx", b"plain text, not a zip").status_code == 415


def test_empty_file_is_rejected(client, admin):
    assert upload(client, admin, "empty.pdf", b"", mime="application/pdf").status_code == 400


def test_file_too_large_is_rejected_with_413(client, db, admin):
    limit = settings.max_upload_bytes
    over_by_a_little = b"%PDF-1.7\n" + b"0" * limit  # streamed past the limit, caught while storing
    response = upload(client, admin, "huge.pdf", over_by_a_little, mime="application/pdf")
    assert response.status_code == 413
    assert f"{settings.MAX_UPLOAD_SIZE_MB} MB" in response.json()["detail"]
    way_over = b"%PDF-1.7\n" + b"0" * (limit + 200_000)  # refused from Content-Length alone
    assert upload(client, admin, "huger.pdf", way_over, mime="application/pdf").status_code == 413
    assert db.query(Document).count() == 0
    assert list((Path(settings.storage_root) / "temp").iterdir()) == []  # no partial files left


def test_exactly_at_the_limit_is_accepted(client, admin):
    data = b"a,b\n" + b"1,2\n" * ((settings.max_upload_bytes - 4) // 4)
    assert len(data) <= settings.max_upload_bytes
    assert upload(client, admin, "big.csv", data, mime="text/csv").status_code == 201


def test_macro_enabled_workbook_is_rejected(client, db, admin):
    buffer = io.BytesIO(samples.make_xlsx())
    with zipfile.ZipFile(buffer, "a") as archive:
        archive.writestr("xl/vbaProject.bin", b"fake macro payload")
    response = upload(client, admin, "macro.xlsx", buffer.getvalue())
    assert response.status_code == 415
    assert "macro" in response.json()["detail"].lower()
    assert db.query(Document).count() == 0


def test_zip_bomb_is_rejected(client, db, admin, monkeypatch):
    monkeypatch.setattr(settings, "MAX_ARCHIVE_UNCOMPRESSED_MB", 1)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("xl/workbook.xml", "<workbook/>")
        archive.writestr("xl/huge.xml", b"0" * (3 * 1024 * 1024))  # compresses to a few KB
    assert len(buffer.getvalue()) < 100_000
    response = upload(client, admin, "bomb.xlsx", buffer.getvalue())
    assert response.status_code == 400
    assert "unreasonable size" in response.json()["detail"]
    assert db.query(Document).count() == 0


def test_hostile_filename_never_reaches_the_filesystem(client, db, admin):
    created = upload_ok(client, admin, "../../../../main.py.pdf", samples.make_text_pdf(), mime="application/pdf")
    assert created["fileName"] == "main.py.pdf"
    assert ".." not in created["fileName"] and "/" not in created["fileName"]
    row = db.get(Document, created["id"])
    assert "main" not in row.storage_key and ".." not in row.storage_key
    assert row.storage_key.startswith("documents/") and row.storage_key.endswith(".pdf")
    root = Path(settings.storage_root).resolve()
    stored = list(root.rglob("*.pdf"))
    assert stored and all(p.resolve().is_relative_to(root) for p in stored)
    # the response never reveals where files live on disk
    assert str(root) not in str(created) and "storage_key" not in str(created).lower()


def test_original_name_is_kept_for_display(client, admin):
    created = upload_ok(client, admin, "Inspection Report (Rev 2).pdf", samples.make_text_pdf())
    assert created["originalFileName"] == "Inspection Report (Rev 2).pdf"


def test_two_uploads_of_the_same_name_do_not_overwrite_each_other(client, db, admin):
    first = upload_ok(client, admin, "same.pdf", samples.make_text_pdf([["one"]]))
    second = upload_ok(client, admin, "same.pdf", samples.make_text_pdf([["two"]]))
    keys = {db.get(Document, first["id"]).storage_key, db.get(Document, second["id"]).storage_key}
    assert len(keys) == 2


def test_default_category_and_description(client, admin):
    created = upload_ok(client, admin, "a.csv", samples.make_csv(), description="  Sorting results  ")
    assert created["documentCategory"] == "OTHER"
    assert created["description"] == "Sorting results"
    created = upload_ok(client, admin, "b.csv", samples.make_csv(), document_category="inspection_report")
    assert created["documentCategory"] == "INSPECTION_REPORT"


def test_invalid_category_or_id_is_rejected(client, admin):
    assert upload(client, admin, "a.csv", samples.make_csv(), document_category="NOPE").status_code == 400
    assert upload(client, admin, "a.csv", samples.make_csv(), supplier_id="abc").status_code == 400


def test_blank_optional_fields_are_treated_as_not_provided(client, admin):
    response = client.post(
        "/api/documents/upload",
        files={"file": ("a.csv", io.BytesIO(samples.make_csv()))},
        data={"supplier_id": "", "quality_issue_id": "", "document_category": "", "description": ""},
        headers=auth(admin),
    )
    assert response.status_code == 201
    assert response.json()["supplierId"] is None


def test_options_endpoint_exposes_categories_and_limits(client, admin):
    options = client.get("/api/documents/options", headers=auth(admin)).json()
    values = {c["value"] for c in options["categories"]}
    assert {"QUALITY_REPORT", "NCR", "COA", "PHOTOS", "OTHER"} <= values and len(values) == 14
    assert {"pdf", "xlsx", "xls", "docx", "jpg", "jpeg", "png", "csv"} == set(options["allowedExtensions"])
    assert options["maxUploadSizeBytes"] == settings.max_upload_bytes
    assert "exe" not in options["allowedExtensions"]
    assert client.get("/api/documents/options").status_code == 401
