from datetime import datetime
from typing import Any, ClassVar

from pydantic import Field

from app.models.enums import DocumentCategory, DocumentStatus, FileType, ProcessingStatus
from app.schemas.base import CamelModel, PartialUpdateModel
from app.schemas.types import text


class DocumentPermissions(CamelModel):
    """What the *current user* may do with this document (computed by the backend)."""

    can_edit: bool
    can_archive: bool
    can_delete: bool
    can_reprocess: bool


class DocumentOut(CamelModel):
    id: int
    document_number: str
    file_name: str
    original_file_name: str
    file_type: FileType
    file_extension: str
    mime_type: str
    file_size: int
    document_category: DocumentCategory
    description: str | None = None
    supplier_id: int | None = None
    supplier_name: str | None = None
    supplier_code: str | None = None
    quality_issue_id: int | None = None
    issue_number: str | None = None
    uploaded_by_id: int | None = None
    uploaded_by_name: str | None = None
    status: DocumentStatus
    processing_status: ProcessingStatus
    processing_error: str | None = None
    version: int = 1
    uploaded_at: datetime
    updated_at: datetime
    processed_at: datetime | None = None
    # Summary of the extraction (null until processing has completed).
    ocr_used: bool | None = None
    page_count: int | None = None
    sheet_count: int | None = None
    character_count: int | None = None


class DocumentDetailOut(DocumentOut):
    checksum_sha256: str
    processing_attempts: int = 0
    archived_at: datetime | None = None
    permissions: DocumentPermissions


class DocumentPage(CamelModel):
    items: list[DocumentOut]
    total: int
    page: int
    limit: int
    pages: int


class DocumentUpdate(PartialUpdateModel):
    """Partial update; omitted fields are left unchanged. `null` detaches a supplier / issue."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"document_category"})

    description: text(2000) | None = None
    document_category: DocumentCategory | None = None
    supplier_id: int | None = None
    quality_issue_id: int | None = None


class DocumentStatusUpdate(CamelModel):
    status: DocumentStatus = Field(description="ACTIVE (restore) or ARCHIVED. Use DELETE to delete.")


class DocumentCounts(CamelModel):
    """Document counters shown on supplier and quality-issue details (active documents only)."""

    total: int = 0
    processed: int = 0
    processing: int = 0  # pending or running
    failed: int = 0


# --- options ---------------------------------------------------------------------------


class LabelledOption(CamelModel):
    value: str
    label: str


class DocumentOptions(CamelModel):
    """Everything a client needs to build upload / filter forms without hard-coding it."""

    categories: list[LabelledOption]
    file_types: list[LabelledOption]
    processing_statuses: list[LabelledOption]
    allowed_extensions: list[str]
    max_upload_size_bytes: int
    ocr_enabled: bool


# --- extraction ------------------------------------------------------------------------


class OCRLineOut(CamelModel):
    text: str
    confidence: float | None = None
    box: list[int] | None = None


class PageOut(CamelModel):
    page_number: int
    text: str
    ocr_used: bool = False
    ocr_confidence: float | None = None
    lines: list[OCRLineOut] = []


class SheetOut(CamelModel):
    name: str
    header_row: int | None = None
    headers: list[str] = []
    rows: list[dict[str, Any]] = []
    row_count: int = 0
    column_count: int = 0
    truncated: bool = False
    column_types: dict[str, str] | None = None


class TableOut(CamelModel):
    index: int
    headers: list[str] = []
    rows: list[list[str]] = []


class ParagraphOut(CamelModel):
    index: int
    text: str
    style: str | None = None
    heading_level: int | None = None


class ExtractionMetadata(CamelModel):
    page_count: int | None = None
    sheet_count: int | None = None
    character_count: int = 0
    ocr_used: bool = False
    ocr_confidence: float | None = None
    # Processor specific values (image width / height, delimiter, truncated, ...).
    details: dict[str, Any] = {}


class DocumentExtractionOut(CamelModel):
    """The normalised extraction: the stable input for Phase 4 analysis.

    `fullText` is exactly what was in the file (or what OCR read from it) - nothing
    here has been interpreted, summarised or verified by an AI model.
    """

    document_id: int
    document_number: str
    document_type: FileType
    file_name: str
    extraction_method: str | None = None
    full_text: str
    pages: list[PageOut] = []
    sheets: list[SheetOut] = []
    tables: list[TableOut] = []
    paragraphs: list[ParagraphOut] = []
    structured_data: dict[str, Any] = {}
    metadata: ExtractionMetadata
    warnings: list[str] = []
    schema_version: int = 1
    processing_started_at: datetime | None = None
    processing_completed_at: datetime | None = None
