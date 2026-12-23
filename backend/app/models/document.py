from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Sequence,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.enums import DocumentCategory, DocumentStatus, ProcessingStatus
from app.models.mixins import TimestampMixin

# Source of the running number in document numbers (DOC-000001); a sequence so
# concurrent uploads can never be issued the same number.
document_number_seq = Sequence("document_number_seq", metadata=Base.metadata)


class Document(Base):
    """Metadata of one uploaded file. The bytes live in storage, never in PostgreSQL."""

    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    document_number: Mapped[str] = mapped_column(String(20), unique=True, index=True)

    # `original_file_name` is what the user's device called the file (path parts and
    # control characters removed). `file_name` is a sanitised version safe to use in
    # headers and listings. Neither is ever used to build a storage path.
    file_name: Mapped[str] = mapped_column(String(255))
    original_file_name: Mapped[str] = mapped_column(String(255))
    file_type: Mapped[str] = mapped_column(String(10), index=True)  # FileType: PDF, EXCEL, ...
    file_extension: Mapped[str] = mapped_column(String(10))  # "pdf", "xlsx", ...
    mime_type: Mapped[str] = mapped_column(String(100))  # canonical type, decided by the server
    file_size: Mapped[int] = mapped_column(BigInteger)
    checksum_sha256: Mapped[str] = mapped_column(String(64), index=True)

    storage_key: Mapped[str] = mapped_column(String(500), unique=True)
    storage_provider: Mapped[str] = mapped_column(String(20))

    document_category: Mapped[str] = mapped_column(
        String(30), default=DocumentCategory.OTHER.value, index=True
    )
    description: Mapped[str | None] = mapped_column(Text)

    supplier_id: Mapped[int | None] = mapped_column(ForeignKey("suppliers.id"), index=True)
    quality_issue_id: Mapped[int | None] = mapped_column(ForeignKey("quality_issues.id"), index=True)
    # Nullable so a development reset can remove a demo user without deleting the file.
    uploaded_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL", name="fk_documents_uploaded_by_id_users"),
        index=True,
    )

    status: Mapped[str] = mapped_column(String(10), default=DocumentStatus.ACTIVE.value, index=True)
    processing_status: Mapped[str] = mapped_column(
        String(12), default=ProcessingStatus.PENDING.value, index=True
    )
    # A short message that is safe to show users (never a traceback or a path).
    processing_error: Mapped[str | None] = mapped_column(String(500))
    processing_attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0")

    # Reserved for future document versioning; Phase 3 never overwrites a stored file.
    version: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    parent_document_id: Mapped[int | None] = mapped_column(ForeignKey("documents.id"))

    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    supplier: Mapped["Supplier | None"] = relationship()  # noqa: F821
    quality_issue: Mapped["QualityIssue | None"] = relationship()  # noqa: F821
    uploaded_by: Mapped["User | None"] = relationship()  # noqa: F821
    extraction: Mapped["DocumentExtraction | None"] = relationship(
        back_populates="document", uselist=False, cascade="all, delete-orphan", passive_deletes=True
    )

    # Flattened names for API responses.
    @property
    def supplier_name(self) -> str | None:
        return self.supplier.name if self.supplier else None

    @property
    def supplier_code(self) -> str | None:
        return self.supplier.supplier_code if self.supplier else None

    @property
    def issue_number(self) -> str | None:
        return self.quality_issue.issue_number if self.quality_issue else None

    @property
    def uploaded_by_name(self) -> str | None:
        return self.uploaded_by.full_name if self.uploaded_by else None

    # Summary of the extraction; the (large) text itself is only loaded by the extraction endpoint.
    @property
    def ocr_used(self) -> bool | None:
        return self.extraction.ocr_used if self.extraction else None

    @property
    def page_count(self) -> int | None:
        return self.extraction.page_count if self.extraction else None

    @property
    def sheet_count(self) -> int | None:
        return self.extraction.sheet_count if self.extraction else None

    @property
    def character_count(self) -> int | None:
        return self.extraction.character_count if self.extraction else None


class DocumentExtraction(TimestampMixin, Base):
    """Normalised content extracted from a document (input for the Phase 4 analysis)."""

    __tablename__ = "document_extractions"

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), unique=True, index=True
    )
    # PYMUPDF_TEXT, PYMUPDF_TEXT_OCR, PANDAS_OPENPYXL, PANDAS_XLRD, PYTHON_DOCX, PANDAS_CSV, PADDLEOCR
    extraction_method: Mapped[str | None] = mapped_column(String(40))
    extracted_text: Mapped[str | None] = mapped_column(Text)
    # Pages / sheets / tables / paragraphs / OCR lines / metadata; see app/services/documents/extraction.py
    structured_data: Mapped[dict | None] = mapped_column(JSONB)
    page_count: Mapped[int | None] = mapped_column(Integer)
    sheet_count: Mapped[int | None] = mapped_column(Integer)
    character_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    ocr_used: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    ocr_confidence: Mapped[float | None] = mapped_column(Float)  # mean over recognised lines, 0..1
    processing_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    processing_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    processing_error: Mapped[str | None] = mapped_column(Text)  # safe message, as on the document

    document: Mapped["Document"] = relationship(back_populates="extraction")
