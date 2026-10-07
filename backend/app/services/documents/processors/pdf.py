"""PDF text extraction with PyMuPDF, falling back to OCR for scanned pages."""

import logging
import re
from pathlib import Path

from app.core.config import settings
from app.models.enums import FileType
from app.services.documents.extraction import (
    METHOD_PDF,
    METHOD_PDF_OCR,
    ExtractionResult,
    TextBudget,
    clean_text,
    json_safe,
)
from app.services.documents.processors.base import (
    CorruptDocumentError,
    DocumentProcessor,
    PasswordProtectedError,
)
from app.services.documents.processors.ocr import OCRProcessor, get_ocr_processor

logger = logging.getLogger("app.documents.pdf")

_MAX_RENDER_SIDE = 3500  # pixels; bigger renders add time but no accuracy


def _meaningful_chars(text: str) -> int:
    return len(re.sub(r"\s", "", text))


def render_page(page, dpi: int):
    """Render a PyMuPDF page to an RGB numpy array, capped to a sane pixel size."""
    import numpy as np
    import pymupdf

    zoom = dpi / 72
    longest = max(page.rect.width, page.rect.height) * zoom
    if longest > _MAX_RENDER_SIDE:
        zoom *= _MAX_RENDER_SIDE / longest
    pixmap = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), colorspace=pymupdf.csRGB, alpha=False)
    return np.frombuffer(pixmap.samples, dtype=np.uint8).reshape(pixmap.height, pixmap.width, 3)


class PDFProcessor(DocumentProcessor):
    file_types = (FileType.PDF,)

    def __init__(self, ocr: OCRProcessor | None = None):
        self._ocr = ocr

    @property
    def ocr(self) -> OCRProcessor:
        return self._ocr or get_ocr_processor()

    def extract(self, path: Path, *, extension: str) -> ExtractionResult:
        import pymupdf

        try:
            document = pymupdf.open(path)
        except Exception as exc:
            raise CorruptDocumentError() from exc

        with document:
            if document.needs_pass or document.is_encrypted:
                raise PasswordProtectedError()
            total_pages = document.page_count
            if total_pages == 0:
                raise CorruptDocumentError("The PDF has no pages.")

            budget = TextBudget(settings.EXTRACT_MAX_TEXT_CHARS)
            pages: list[dict] = []
            warnings: list[str] = []
            blocks: list[str] = []
            scanned_pages = 0
            ocr_pages = 0
            ocr_skipped = 0
            confidences: list[float] = []
            page_limit = min(total_pages, settings.EXTRACT_MAX_PDF_PAGES)

            for index in range(page_limit):
                try:
                    page = document[index]
                    native = clean_text(page.get_text("text")).strip()
                except Exception as exc:
                    raise CorruptDocumentError() from exc

                page_text, page_ocr, page_confidence, lines = native, False, None, []
                if _meaningful_chars(native) < settings.OCR_MIN_CHARS_PER_PAGE:
                    scanned_pages += 1
                    if self.ocr.enabled and ocr_pages < settings.OCR_MAX_PDF_PAGES:
                        ocr_page = self.ocr.recognize(render_page(page, settings.OCR_RENDER_DPI))
                        ocr_pages += 1
                        ocr_text = clean_text(ocr_page.text).strip()
                        if _meaningful_chars(ocr_text) > _meaningful_chars(native):
                            page_text, page_ocr = ocr_text, True
                            page_confidence = ocr_page.confidence
                            lines = ocr_page.to_dict_lines()
                            if page_confidence is not None:
                                confidences.append(page_confidence)
                    elif self.ocr.enabled:
                        ocr_skipped += 1

                kept = budget.take(page_text)
                pages.append(
                    {
                        "page_number": index + 1,
                        "text": kept,
                        "ocr_used": page_ocr,
                        "ocr_confidence": page_confidence,
                        "lines": lines,
                    }
                )
                blocks.append(f"Page {index + 1}:\n{kept}")

            if total_pages > page_limit:
                warnings.append(f"Only the first {page_limit} of {total_pages} pages were extracted.")
            if scanned_pages and not self.ocr.enabled:
                warnings.append(
                    f"{scanned_pages} page(s) contain little or no selectable text and look scanned, "
                    "but OCR is disabled on this server."
                )
            if ocr_skipped:
                warnings.append(
                    f"OCR was applied to the first {ocr_pages} scanned page(s); {ocr_skipped} more were skipped."
                )
            if budget.truncated:
                warnings.append("The extracted text was truncated because the document is very large.")

            info = {k: json_safe(v) for k, v in (document.metadata or {}).items() if v}
            ocr_used = any(p["ocr_used"] for p in pages)
            return ExtractionResult(
                method=METHOD_PDF_OCR if ocr_used else METHOD_PDF,
                full_text="\n\n".join(blocks),
                pages=pages,
                page_count=total_pages,
                ocr_used=ocr_used,
                ocr_confidence=round(sum(confidences) / len(confidences), 4) if confidences else None,
                details={"pdf_info": info},
                metadata={
                    "page_count": total_pages,
                    "pages_extracted": page_limit,
                    "scanned_pages_detected": scanned_pages,
                    "pages_ocr": ocr_pages,
                    "truncated": budget.truncated or total_pages > page_limit,
                },
                warnings=warnings,
            )
