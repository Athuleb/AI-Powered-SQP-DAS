"""Real PaddleOCR runs (no fakes). Skipped when paddleocr is not installed (e.g. Python 3.14)."""

import pytest

pytest.importorskip("paddleocr", reason="PaddleOCR is not installed in this environment")

from app.models.enums import Role  # noqa: E402
from app.services.documents.processors import ImageProcessor, PDFProcessor, set_ocr_processor  # noqa: E402
from app.tools import sample_documents as samples  # noqa: E402
from tests.doc_helpers import get, upload_ok  # noqa: E402
from tests.factories import make_user  # noqa: E402

LINES = ["SUPPLIER NCR REPORT", "Part ABC-001 bore 10.02 mm", "Lot 2026-10-A rejected"]


@pytest.fixture(autouse=True)
def real_ocr():
    set_ocr_processor(None)  # use the real, lazily-loaded engine
    yield
    set_ocr_processor(None)


def normalised(text: str) -> str:
    return " ".join(text.upper().split())


def test_real_ocr_reads_a_png(tmp_path):
    path = tmp_path / "p.png"
    path.write_bytes(samples.make_png(LINES))
    result = ImageProcessor().extract(path, extension="png")
    text = normalised(result.full_text)
    assert result.ocr_used and "SUPPLIER NCR REPORT" in text and "ABC-001" in text and "2026-10-A" in text
    assert 0.5 < result.ocr_confidence <= 1.0


def test_real_ocr_reads_a_scanned_pdf(tmp_path):
    path = tmp_path / "s.pdf"
    path.write_bytes(samples.make_scanned_pdf(LINES))
    result = PDFProcessor().extract(path, extension="pdf")
    assert result.ocr_used and result.page_count == 1 and result.method == "PYMUPDF+PADDLEOCR"
    assert "SUPPLIER NCR REPORT" in normalised(result.pages[0]["text"])


def test_real_ocr_through_the_api(client, db):
    admin = make_user(db, Role.ADMIN)
    created = upload_ok(client, admin, "photo.jpg", samples.make_jpeg(LINES))
    detail = get(client, admin, f"/{created['id']}").json()
    assert detail["processingStatus"] == "COMPLETED" and detail["ocrUsed"] is True
    data = get(client, admin, f"/{created['id']}/extraction").json()
    assert "ABC-001" in data["fullText"] and data["metadata"]["ocrUsed"] is True
    assert data["pages"][0]["lines"], "line-level results with confidence are returned"
