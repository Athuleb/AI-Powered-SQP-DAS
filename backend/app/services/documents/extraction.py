"""The normalised extraction format.

Every processor returns an `ExtractionResult`; `DocumentProcessingService` stores it
in `document_extractions`:

    extracted_text   <- result.full_text             (what a language model will read in Phase 4)
    structured_data  <- result.to_structured_data()  (JSONB, shape below)
    page_count / sheet_count / character_count / ocr_used / ocr_confidence  (columns)

Shape of ``structured_data`` (snake_case keys; every list may be empty)::

    {
      "schema_version": 1,
      "pages":      [{"page_number": 1, "text": "...", "ocr_used": false,
                      "ocr_confidence": null, "lines": [{"text", "confidence", "box"}]}],
      "sheets":     [{"name", "header_row", "headers", "rows": [{"<header>": value}],
                      "row_count", "column_count", "truncated"}],
      "tables":     [{"index", "headers", "rows": [[...]]}],          # Word tables
      "paragraphs": [{"index", "text", "style", "heading_level"}],    # Word body
      "details":    {...},      # processor specific extras (document properties, ...)
      "metadata":   {...},      # width / height / format / pdf info / truncated ...
      "warnings":   ["..."]     # things a human should know (OCR disabled, rows truncated, ...)
    }

Nothing here is interpreted or summarised: the content is exactly what was in the file.
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Any

SCHEMA_VERSION = 1

# Extraction methods recorded in `document_extractions.extraction_method`.
METHOD_PDF = "PYMUPDF"
METHOD_PDF_OCR = "PYMUPDF+PADDLEOCR"
METHOD_EXCEL_XLSX = "PANDAS_OPENPYXL"
METHOD_EXCEL_XLS = "PANDAS_XLRD"
METHOD_WORD = "PYTHON_DOCX"
METHOD_CSV = "PANDAS_CSV"
METHOD_IMAGE_OCR = "PADDLEOCR"
METHOD_IMAGE_NO_OCR = "PILLOW"


@dataclass
class ExtractionResult:
    method: str
    full_text: str = ""
    pages: list[dict[str, Any]] = field(default_factory=list)
    sheets: list[dict[str, Any]] = field(default_factory=list)
    tables: list[dict[str, Any]] = field(default_factory=list)
    paragraphs: list[dict[str, Any]] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    page_count: int | None = None
    sheet_count: int | None = None
    ocr_used: bool = False
    ocr_confidence: float | None = None

    def to_structured_data(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "pages": self.pages,
            "sheets": self.sheets,
            "tables": self.tables,
            "paragraphs": self.paragraphs,
            "details": self.details,
            "metadata": self.metadata,
            "warnings": self.warnings,
        }


class TextBudget:
    """Caps the total amount of text kept from one document (EXTRACT_MAX_TEXT_CHARS)."""

    def __init__(self, limit: int):
        self.limit = limit
        self.used = 0
        self.truncated = False

    def take(self, text: str) -> str:
        remaining = self.limit - self.used
        if remaining <= 0:
            self.truncated = True
            return ""
        if len(text) > remaining:
            self.truncated = True
            text = text[:remaining]
        self.used += len(text)
        return text


def json_safe(value: Any) -> Any:
    """Convert a cell / metadata value to something JSON (and JSONB) can store.

    Spreadsheet content is treated purely as data: strings stay strings, even if they
    start with "=" - nothing is ever evaluated.
    """
    if value is None:
        return None
    if isinstance(value, str):
        return value.replace("\x00", "")  # PostgreSQL JSONB cannot store NUL
    if isinstance(value, bool | int):
        return value
    if isinstance(value, float):
        return None if value != value or value in (float("inf"), float("-inf")) else value
    if isinstance(value, datetime | date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    # numpy scalars, pandas Timestamps / NaT, anything else
    try:
        import pandas as pd

        if pd.isna(value):
            return None
        if isinstance(value, pd.Timestamp):
            return value.isoformat()
        if hasattr(value, "item"):
            return json_safe(value.item())
    except (TypeError, ValueError):
        pass
    return str(value)


def clean_text(text: str) -> str:
    """Remove NUL characters (PostgreSQL rejects them) and normalise line endings."""
    return text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
