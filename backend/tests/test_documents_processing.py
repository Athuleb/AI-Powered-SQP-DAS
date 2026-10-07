"""Extraction quality and failure handling, per document type (OCR faked; real OCR in test_ocr_real.py)."""

import io
import zipfile

import pytest

from app.core.config import settings
from app.models.document import Document, DocumentExtraction
from app.models.enums import Role
from app.services.documents.processing import INTERRUPTED_MESSAGE, DocumentProcessingService
from app.services.documents.processors import (
    CorruptDocumentError,
    CSVProcessor,
    ExcelProcessor,
    ImageProcessor,
    OCRUnavailableError,
    PasswordProtectedError,
    PDFProcessor,
    WordProcessor,
    set_ocr_processor,
)
from app.tools import sample_documents as samples
from tests.doc_helpers import FakeOCREngine, get, install_fake_ocr, upload_ok
from tests.factories import auth, make_user


@pytest.fixture(autouse=True)
def fake_ocr():
    engine = install_fake_ocr()
    yield engine
    set_ocr_processor(None)


@pytest.fixture
def admin(db):
    return make_user(db, Role.ADMIN)


def write(tmp_path, name, data):
    path = tmp_path / name
    path.write_bytes(data)
    return path


# --- PDF -----------------------------------------------------------------------------------


def test_text_pdf_is_extracted_page_by_page(tmp_path, fake_ocr):
    path = write(tmp_path, "a.pdf", samples.make_text_pdf())
    result = PDFProcessor().extract(path, extension="pdf")
    assert result.page_count == 2 and len(result.pages) == 2
    assert result.pages[0]["page_number"] == 1 and "Bore diameter 10.02 mm" in result.pages[0]["text"]
    assert "Containment: 100% sort." in result.pages[1]["text"]
    assert result.full_text.startswith("Page 1:\n") and "\n\nPage 2:\n" in result.full_text
    assert result.ocr_used is False and fake_ocr.calls == 0  # text PDFs never touch OCR
    assert result.method == "PYMUPDF"


def test_scanned_pdf_is_detected_and_ocred(tmp_path, fake_ocr):
    path = write(tmp_path, "scan.pdf", samples.make_scanned_pdf())
    result = PDFProcessor().extract(path, extension="pdf")
    assert fake_ocr.calls == 1
    assert result.ocr_used is True and result.method == "PYMUPDF+PADDLEOCR"
    assert result.pages[0]["text"] == "SCANNED TEXT 123"
    assert result.pages[0]["ocr_used"] is True and result.pages[0]["ocr_confidence"] == 0.93
    assert result.pages[0]["lines"][0]["box"] == [1, 2, 30, 40]
    assert result.ocr_confidence == 0.93
    assert result.metadata["scanned_pages_detected"] == 1


def test_mixed_pdf_only_ocrs_the_scanned_pages(tmp_path, fake_ocr):
    import pymupdf

    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((60, 80), "This page has plenty of real selectable text on it.", fontsize=12)
    scan = document.new_page(width=595, height=420)
    scan.insert_image(scan.rect, stream=samples.make_png())
    path = write(tmp_path, "mixed.pdf", document.tobytes())
    result = PDFProcessor().extract(path, extension="pdf")
    assert fake_ocr.calls == 1
    assert [p["ocr_used"] for p in result.pages] == [False, True]
    assert "selectable text" in result.pages[0]["text"]


def test_scanned_pdf_with_ocr_disabled_completes_with_a_warning(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "OCR_ENABLED", False)
    result = PDFProcessor().extract(write(tmp_path, "s.pdf", samples.make_scanned_pdf()), extension="pdf")
    assert result.ocr_used is False
    assert any("OCR is disabled" in w for w in result.warnings)


def test_ocr_page_cap_is_applied(tmp_path, fake_ocr, monkeypatch):
    import pymupdf

    monkeypatch.setattr(settings, "OCR_MAX_PDF_PAGES", 1)
    document = pymupdf.open()
    for _ in range(3):
        page = document.new_page(width=595, height=420)
        page.insert_image(page.rect, stream=samples.make_png())
    result = PDFProcessor().extract(write(tmp_path, "m.pdf", document.tobytes()), extension="pdf")
    assert fake_ocr.calls == 1 and result.metadata["pages_ocr"] == 1
    assert any("skipped" in w for w in result.warnings)


def test_corrupt_and_encrypted_pdfs_fail_with_safe_errors(tmp_path):
    import pymupdf

    with pytest.raises(CorruptDocumentError):
        PDFProcessor().extract(write(tmp_path, "bad.pdf", samples.make_corrupt_pdf()), extension="pdf")
    document = pymupdf.open()
    document.new_page().insert_text((50, 50), "secret")
    locked = document.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="pw", owner_pw="pw")
    with pytest.raises(PasswordProtectedError):
        PDFProcessor().extract(write(tmp_path, "locked.pdf", locked), extension="pdf")


# --- images / OCR ----------------------------------------------------------------------------


def test_image_metadata_and_ocr(tmp_path, fake_ocr):
    path = write(tmp_path, "p.png", samples.make_png())
    result = ImageProcessor().extract(path, extension="png")
    assert result.ocr_used is True and result.full_text == "SCANNED TEXT 123"
    assert result.metadata["width"] == 1500 and result.metadata["format"] == "PNG"
    assert result.pages[0]["lines"][0]["confidence"] == 0.93
    assert result.method == "PADDLEOCR"


def test_transparent_png_is_flattened_onto_white_before_ocr(tmp_path):
    from PIL import Image

    seen = {}

    class Spy(FakeOCREngine):
        def recognize(self, image):
            seen["corner"] = tuple(int(v) for v in image[0, 0])
            return super().recognize(image)

    from app.services.documents.processors import OCRProcessor

    engine = Spy()
    set_ocr_processor(OCRProcessor(engine_factory=lambda: engine))
    buffer = io.BytesIO()
    Image.new("RGBA", (50, 50), (0, 0, 0, 0)).save(buffer, format="PNG")
    ImageProcessor().extract(write(tmp_path, "t.png", buffer.getvalue()), extension="png")
    assert seen["corner"] == (255, 255, 255)


def test_image_with_no_text_completes_with_a_note(tmp_path):
    install_fake_ocr(text="")
    result = ImageProcessor().extract(write(tmp_path, "blank.png", samples.make_png()), extension="png")
    assert result.full_text == "" and any("No text" in w for w in result.warnings)


def test_corrupt_image_fails_safely(tmp_path):
    with pytest.raises(CorruptDocumentError):
        ImageProcessor().extract(write(tmp_path, "x.png", b"\x89PNG\r\n\x1a\n" + b"junk" * 50), extension="png")


def test_ocr_engine_failure_is_a_safe_error(tmp_path):
    install_fake_ocr(fail=True)
    with pytest.raises(OCRUnavailableError) as caught:
        ImageProcessor().extract(write(tmp_path, "p.png", samples.make_png()), extension="png")
    assert "secret" not in caught.value.user_message and "line 12" not in caught.value.user_message


def test_ocr_engine_that_cannot_load_is_reported_as_unavailable(tmp_path):
    from app.services.documents.processors import OCRProcessor

    def broken_factory():
        raise ImportError("no paddle here")

    set_ocr_processor(OCRProcessor(engine_factory=broken_factory))
    with pytest.raises(OCRUnavailableError):
        ImageProcessor().extract(write(tmp_path, "p.png", samples.make_png()), extension="png")


# --- Excel ---------------------------------------------------------------------------------


def test_excel_sheets_rows_columns_and_headers(tmp_path):
    path = write(tmp_path, "r.xlsx", samples.make_xlsx())
    result = ExcelProcessor().extract(path, extension="xlsx")
    assert result.sheet_count == 2 and [s["name"] for s in result.sheets] == ["Inspection", "Notes"]
    sheet = result.sheets[0]
    assert sheet["headers"] == ["Part Number", "Dimension", "Specification", "Measured", "Result"]
    assert sheet["row_count"] == 3 and sheet["column_count"] == 5 and sheet["header_row"] == 1
    assert sheet["rows"][0] == {
        "Part Number": "ABC-001", "Dimension": "Bore diameter",
        "Specification": "10.00 ± 0.05", "Measured": 10.02, "Result": "PASS",
    }
    assert "ABC-001 | Bore diameter | 10.00 ± 0.05 | 10.02 | PASS" in result.full_text
    assert result.method == "PANDAS_OPENPYXL"


def test_title_rows_above_the_header_are_skipped(tmp_path):
    rows = [["Supplier inspection summary", None, None], [None, None, None],
            ["Part", "Qty", "Result"], ["A", 1, "PASS"], ["B", 2, "FAIL"]]
    result = ExcelProcessor().extract(write(tmp_path, "t.xlsx", samples.make_xlsx({"S": rows})), extension="xlsx")
    sheet = result.sheets[0]
    assert sheet["headers"] == ["Part", "Qty", "Result"] and sheet["row_count"] == 2
    assert sheet["header_row"] == 2  # second non-empty row


def test_blank_and_duplicate_headers_are_made_unique(tmp_path):
    rows = [["Value", "Value", None, "Result"], [1, 2, 3, "PASS"]]
    sheet = ExcelProcessor().extract(write(tmp_path, "d.xlsx", samples.make_xlsx({"S": rows})), extension="xlsx").sheets[0]
    assert sheet["headers"] == ["Value", "Value (2)", "Column 3", "Result"]


def test_formulas_are_never_evaluated_and_text_stays_text(tmp_path):
    from openpyxl import Workbook

    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Item", "Formula"])
    sheet.append(["a", "=1+1"])  # a real formula: no cached value because Excel never calculated it
    sheet.append(["b", "=cmd|' /C calc'!A0"])  # classic spreadsheet-injection payload
    buffer = io.BytesIO()
    workbook.save(buffer)
    result = ExcelProcessor().extract(write(tmp_path, "f.xlsx", buffer.getvalue()), extension="xlsx")
    values = [row["Formula"] for row in result.sheets[0]["rows"]]
    assert 2 not in values and 2.0 not in values  # nothing was calculated
    assert all(v is None or v != 2 for v in values)


def test_legacy_xls_is_supported(tmp_path):
    result = ExcelProcessor().extract(write(tmp_path, "o.xls", samples.make_xls()), extension="xls")
    assert result.sheets[0]["row_count"] == 3 and result.method == "PANDAS_XLRD"
    assert result.sheets[0]["rows"][1]["Result"] == "FAIL"


def test_row_cap_truncates_large_sheets(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "EXTRACT_MAX_ROWS_PER_SHEET", 5)
    rows = [["n", "v"]] + [[i, i * 2] for i in range(200)]
    result = ExcelProcessor().extract(write(tmp_path, "big.xlsx", samples.make_xlsx({"S": rows})), extension="xlsx")
    assert result.sheets[0]["row_count"] == 5 and result.sheets[0]["truncated"] is True
    assert any("first 5 rows" in w for w in result.warnings)


def test_invalid_excel_files_fail_safely(tmp_path):
    with pytest.raises(CorruptDocumentError):
        ExcelProcessor().extract(write(tmp_path, "bad.xlsx", b"PK\x03\x04 not really a workbook"), extension="xlsx")
    with pytest.raises(CorruptDocumentError):
        ExcelProcessor().extract(write(tmp_path, "bad.xls", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1 junk"), extension="xls")


# --- Word ------------------------------------------------------------------------------------


def test_word_paragraphs_headings_tables_and_properties(tmp_path):
    result = WordProcessor().extract(write(tmp_path, "r.docx", samples.make_docx()), extension="docx")
    assert [p["text"] for p in result.paragraphs][:2] == [
        "Supplier Response - NCR 17",
        "We confirm the flange thickness deviation on lot 2026-10-A.",
    ]
    assert result.paragraphs[0]["heading_level"] == 1 and result.paragraphs[1]["heading_level"] is None
    assert result.details["headings"] == [
        {"level": 1, "text": "Supplier Response - NCR 17"}, {"level": 2, "text": "Containment"}]
    assert result.tables == [{"index": 1, "headers": ["Lot", "Qty", "Status"],
                              "rows": [["2026-10-A", "500", "Sorted"], ["2026-10-B", "300", "Clear"]]}]
    assert "Lot | Qty | Status" in result.full_text
    assert result.details["properties"]["author"] == "ABC Manufacturing"
    assert result.method == "PYTHON_DOCX"


def test_corrupt_docx_fails_safely(tmp_path):
    with pytest.raises(CorruptDocumentError):
        WordProcessor().extract(write(tmp_path, "bad.docx", b"PK\x03\x04 broken"), extension="docx")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("hello.txt", "a valid zip that is not a Word document")
    with pytest.raises(CorruptDocumentError):
        WordProcessor().extract(write(tmp_path, "zip.docx", buffer.getvalue()), extension="docx")


# --- CSV -------------------------------------------------------------------------------------


def test_csv_headers_rows_types_counts(tmp_path):
    result = CSVProcessor().extract(write(tmp_path, "m.csv", samples.make_csv()), extension="csv")
    sheet = result.sheets[0]
    assert sheet["headers"][0] == "Part Number" and sheet["row_count"] == 3 and sheet["column_count"] == 5
    assert sheet["column_types"]["Measured"] == "number" and sheet["column_types"]["Result"] == "text"
    assert result.metadata["delimiter"] == ","


def test_csv_semicolons_latin1_and_ragged_rows(tmp_path):
    raw = "Teil;Maß;Ergebnis\nA;1,5;OK\nB;2,5;NOK;extra;columns\nC;3,5;OK\n".encode("cp1252")
    result = CSVProcessor().extract(write(tmp_path, "de.csv", raw), extension="csv")
    sheet = result.sheets[0]
    assert sheet["headers"] == ["Teil", "Maß", "Ergebnis"]
    assert result.metadata["delimiter"] == ";" and result.metadata["encoding"] == "cp1252"
    assert sheet["row_count"] == 2 and any("malformed" in w for w in result.warnings)


def test_empty_csv_fails_safely(tmp_path):
    with pytest.raises(CorruptDocumentError):
        CSVProcessor().extract(write(tmp_path, "e.csv", b"\n\n"), extension="csv")


# --- end to end through the service ----------------------------------------------------------


def extraction(client, user, doc_id):
    response = get(client, user, f"/{doc_id}/extraction")
    assert response.status_code == 200, response.text
    return response.json()


def test_extraction_view_is_normalised_for_every_type(client, admin):
    pdf = upload_ok(client, admin, "r.pdf", samples.make_text_pdf())
    data = extraction(client, admin, pdf["id"])
    assert data["documentType"] == "PDF" and data["metadata"]["pageCount"] == 2
    assert data["pages"][1]["pageNumber"] == 2 and data["fullText"].startswith("Page 1:")
    assert data["metadata"]["ocrUsed"] is False and data["metadata"]["characterCount"] == len(data["fullText"])
    assert data["documentNumber"] == pdf["documentNumber"] and data["schemaVersion"] == 1

    xlsx = extraction(client, admin, upload_ok(client, admin, "r.xlsx", samples.make_xlsx())["id"])
    assert xlsx["documentType"] == "EXCEL" and xlsx["metadata"]["sheetCount"] == 2
    assert xlsx["sheets"][0]["rows"][0]["Part Number"] == "ABC-001"

    docx = extraction(client, admin, upload_ok(client, admin, "r.docx", samples.make_docx())["id"])
    assert docx["documentType"] == "WORD" and docx["tables"][0]["headers"] == ["Lot", "Qty", "Status"]
    assert docx["structuredData"]["headings"][0]["text"] == "Supplier Response - NCR 17"

    png = extraction(client, admin, upload_ok(client, admin, "r.png", samples.make_png())["id"])
    assert png["documentType"] == "IMAGE" and png["metadata"]["ocrUsed"] is True
    assert png["metadata"]["details"]["width"] == 1500 and png["metadata"]["ocrConfidence"] == 0.93
    assert png["fullText"] == "SCANNED TEXT 123"


@pytest.mark.parametrize(
    "name, data",
    [("bad.pdf", samples.make_corrupt_pdf()),
     ("bad.xlsx", b"PK\x03\x04 broken workbook"),
     ("bad.docx", b"PK\x03\x04 broken document"),
     ("bad.png", b"\x89PNG\r\n\x1a\n" + b"x" * 64)],
)
def test_corrupted_documents_fail_safely_without_leaking_internals(client, db, admin, name, data):
    created = upload_ok(client, admin, name, data)
    detail = get(client, admin, f"/{created['id']}").json()
    assert detail["processingStatus"] == "FAILED"
    message = detail["processingError"]
    assert message and len(message) < 200
    for leak in ("Traceback", "/Users", "/tmp", "File \"", ".py", "postgresql", "Exception"):
        assert leak not in message
    assert detail["processedAt"] is None
    # extraction is not served for a failed document, and says why
    response = get(client, admin, f"/{created['id']}/extraction")
    assert response.status_code == 409 and response.json()["detail"] == message


def test_unexpected_crash_is_hidden_behind_a_generic_message(client, admin, monkeypatch):
    def explode(self, path, *, extension):
        raise RuntimeError("secret internals at /var/db/password.txt")

    monkeypatch.setattr(PDFProcessor, "extract", explode)
    created = upload_ok(client, admin, "r.pdf", samples.make_text_pdf())
    detail = get(client, admin, f"/{created['id']}").json()
    assert detail["processingStatus"] == "FAILED"
    assert detail["processingError"] == "The document could not be processed. Please try again or upload another copy."
    assert "secret" not in str(detail)


def test_ocr_failure_marks_the_document_failed_and_reprocess_recovers(client, db, admin):
    install_fake_ocr(fail=True)
    created = upload_ok(client, admin, "scan.png", samples.make_png())
    assert get(client, admin, f"/{created['id']}").json()["processingStatus"] == "FAILED"
    assert "OCR" in get(client, admin, f"/{created['id']}").json()["processingError"]

    install_fake_ocr()  # the OCR problem is fixed
    again = client.post(f"/api/documents/{created['id']}/process", headers=auth(admin))
    assert again.status_code == 202 and again.json()["processingStatus"] == "PENDING"
    detail = get(client, admin, f"/{created['id']}").json()
    assert detail["processingStatus"] == "COMPLETED" and detail["processingError"] is None
    assert detail["processingAttempts"] == 2
    assert db.query(DocumentExtraction).filter_by(document_id=created["id"]).count() == 1  # replaced, not duplicated


def test_reprocessing_replaces_old_content_and_a_failed_rerun_clears_it(client, db, admin, monkeypatch):
    created = upload_ok(client, admin, "r.pdf", samples.make_text_pdf())
    assert extraction(client, admin, created["id"])["fullText"]
    monkeypatch.setattr(PDFProcessor, "extract", lambda self, path, *, extension: (_ for _ in ()).throw(CorruptDocumentError()))
    client.post(f"/api/documents/{created['id']}/process", headers=auth(admin))
    db.expire_all()
    row = db.query(DocumentExtraction).filter_by(document_id=created["id"]).one()
    assert row.extracted_text is None and row.structured_data is None and row.processing_error


def test_document_cannot_be_processed_twice_at_once(client, db, admin):
    created = upload_ok(client, admin, "r.csv", samples.make_csv())
    row = db.get(Document, created["id"])
    row.processing_status = "PROCESSING"
    db.commit()
    assert client.post(f"/api/documents/{created['id']}/process", headers=auth(admin)).status_code == 409
    # the job itself also refuses to claim a document that is not PENDING
    DocumentProcessingService().process(created["id"])
    db.expire_all()
    assert db.get(Document, created["id"]).processing_status == "PROCESSING"


def test_startup_recovery_fails_interrupted_jobs(client, db, admin):
    created = upload_ok(client, admin, "r.csv", samples.make_csv())
    row = db.get(Document, created["id"])
    row.processing_status = "PROCESSING"
    db.commit()
    assert DocumentProcessingService().recover_interrupted_jobs() == 1
    db.expire_all()
    row = db.get(Document, created["id"])
    assert row.processing_status == "FAILED" and row.processing_error == INTERRUPTED_MESSAGE
    # ...and the user can simply reprocess it
    assert client.post(f"/api/documents/{created['id']}/process", headers=auth(admin)).status_code == 202
    assert get(client, admin, f"/{created['id']}").json()["processingStatus"] == "COMPLETED"


def test_missing_stored_file_fails_processing_with_a_clear_message(client, db, admin):
    created = upload_ok(client, admin, "r.csv", samples.make_csv())
    from app.services.storage import get_storage

    get_storage().delete(db.get(Document, created["id"]).storage_key)
    client.post(f"/api/documents/{created['id']}/process", headers=auth(admin))
    detail = get(client, admin, f"/{created['id']}").json()
    assert detail["processingStatus"] == "FAILED" and "could not be found" in detail["processingError"]
