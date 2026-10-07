"""Document use-cases: upload, list, read, update, archive, delete, reprocess, download, extraction."""

import logging
import math
from datetime import UTC, datetime

from fastapi import UploadFile
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session, defer, joinedload

from app.core import permissions
from app.core.config import settings
from app.core.errors import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    PayloadTooLargeError,
    ServiceError,
    ServiceUnavailableError,
)
from app.models.document import Document, DocumentExtraction, document_number_seq
from app.models.enums import DocumentCategory, DocumentStatus, FileType, ProcessingStatus
from app.models.quality_issue import QualityIssue
from app.models.supplier import Supplier
from app.models.user import User
from app.schemas.document import (
    DocumentCounts,
    DocumentDetailOut,
    DocumentExtractionOut,
    DocumentOptions,
    DocumentOut,
    DocumentPage,
    DocumentPermissions,
    DocumentUpdate,
    ExtractionMetadata,
    LabelledOption,
)
from app.services.documents import file_types
from app.services.documents.extraction import SCHEMA_VERSION
from app.services.query_utils import like_pattern
from app.services.storage import (
    FileTooLargeError,
    StorageError,
    StorageObjectNotFound,
    generate_storage_key,
    get_storage,
)

logger = logging.getLogger("app.documents")

CATEGORY_LABELS = {
    DocumentCategory.QUALITY_REPORT: "Quality Report",
    DocumentCategory.INSPECTION_REPORT: "Inspection Report",
    DocumentCategory.SUPPLIER_REPORT: "Supplier Report",
    DocumentCategory.DRAWING: "Drawing",
    DocumentCategory.SPECIFICATION: "Specification",
    DocumentCategory.TEST_REPORT: "Test Report",
    DocumentCategory.COA: "Certificate of Analysis (COA)",
    DocumentCategory.CERTIFICATE: "Certificate",
    DocumentCategory.NCR: "Non-Conformance Report (NCR)",
    DocumentCategory.CUSTOMER_COMPLAINT: "Customer Complaint",
    DocumentCategory.CORRECTIVE_ACTION: "Corrective Action",
    DocumentCategory.AUDIT_REPORT: "Audit Report",
    DocumentCategory.PHOTOS: "Photos",
    DocumentCategory.OTHER: "Other",
}
FILE_TYPE_LABELS = {
    FileType.PDF: "PDF",
    FileType.EXCEL: "Excel",
    FileType.WORD: "Word",
    FileType.IMAGE: "Image",
    FileType.CSV: "CSV",
}
PROCESSING_LABELS = {
    ProcessingStatus.PENDING: "Pending",
    ProcessingStatus.PROCESSING: "Processing",
    ProcessingStatus.COMPLETED: "Completed",
    ProcessingStatus.FAILED: "Failed",
}

# Related rows needed for responses. The (large) extracted text and JSON are deferred:
# lists only need the small summary columns, the extraction endpoint loads the rest.
_EAGER = (
    joinedload(Document.supplier),
    joinedload(Document.quality_issue),
    joinedload(Document.uploaded_by),
    joinedload(Document.extraction).options(
        defer(DocumentExtraction.extracted_text), defer(DocumentExtraction.structured_data)
    ),
)


def get_options() -> DocumentOptions:
    return DocumentOptions(
        categories=[LabelledOption(value=c.value, label=CATEGORY_LABELS[c]) for c in DocumentCategory],
        file_types=[LabelledOption(value=t.value, label=FILE_TYPE_LABELS[t]) for t in FileType],
        processing_statuses=[LabelledOption(value=s.value, label=PROCESSING_LABELS[s]) for s in ProcessingStatus],
        allowed_extensions=list(file_types.ALLOWED_EXTENSIONS),
        max_upload_size_bytes=settings.max_upload_bytes,
        ocr_enabled=settings.OCR_ENABLED,
    )


# --- reads -----------------------------------------------------------------------------


def _load(db: Session, document_id: int) -> Document | None:
    return db.scalars(
        select(Document)
        .options(*_EAGER)
        .where(Document.id == document_id)
        .execution_options(populate_existing=True)
    ).first()


def get_document_model(db: Session, user: User, document_id: int) -> Document:
    """A document the user may see; unknown, deleted and hidden documents are all "not found"."""
    document = _load(db, document_id)
    if (
        document is None
        or document.status == DocumentStatus.DELETED.value
        or not permissions.can_view_document(user, document)
    ):
        raise NotFoundError("Document not found.")
    return document


def to_detail(document: Document, user: User) -> DocumentDetailOut:
    can_manage = permissions.can_manage_document(user, document)
    return DocumentDetailOut(
        **DocumentOut.model_validate(document).model_dump(),
        checksum_sha256=document.checksum_sha256,
        processing_attempts=document.processing_attempts,
        archived_at=document.archived_at,
        permissions=DocumentPermissions(
            can_edit=can_manage,
            can_archive=can_manage,
            can_delete=permissions.can_delete_document(user),
            can_reprocess=can_manage and document.status == DocumentStatus.ACTIVE.value,
        ),
    )


def get_document(db: Session, user: User, document_id: int) -> DocumentDetailOut:
    return to_detail(get_document_model(db, user, document_id), user)


def list_documents(
    db: Session,
    user: User,
    *,
    page: int,
    limit: int,
    supplier_id: int | None = None,
    quality_issue_id: int | None = None,
    category: DocumentCategory | None = None,
    file_type: FileType | None = None,
    processing_status: ProcessingStatus | None = None,
    status: DocumentStatus | None = None,
    search: str | None = None,
) -> DocumentPage:
    # Archived documents are hidden unless asked for; deleted ones are never listed.
    wanted_status = status if status in (DocumentStatus.ACTIVE, DocumentStatus.ARCHIVED) else DocumentStatus.ACTIVE
    conditions = [Document.status == wanted_status.value]
    if permissions.is_supplier_user(user):
        # Scoped in SQL, so other suppliers' rows are never loaded.
        conditions.append(Document.supplier_id == (user.supplier_id or -1))
    if supplier_id is not None:
        conditions.append(Document.supplier_id == supplier_id)
    if quality_issue_id is not None:
        conditions.append(Document.quality_issue_id == quality_issue_id)
    if category is not None:
        conditions.append(Document.document_category == category.value)
    if file_type is not None:
        conditions.append(Document.file_type == file_type.value)
    if processing_status is not None:
        conditions.append(Document.processing_status == processing_status.value)

    base = (
        select(Document)
        .outerjoin(Supplier, Document.supplier_id == Supplier.id)
        .outerjoin(QualityIssue, Document.quality_issue_id == QualityIssue.id)
    )
    if search and search.strip():
        pattern = like_pattern(search)
        conditions.append(
            or_(
                Document.document_number.ilike(pattern, escape="\\"),
                Document.file_name.ilike(pattern, escape="\\"),
                Document.original_file_name.ilike(pattern, escape="\\"),
                Document.description.ilike(pattern, escape="\\"),
                Supplier.name.ilike(pattern, escape="\\"),
                QualityIssue.issue_number.ilike(pattern, escape="\\"),
            )
        )

    total = db.scalar(select(func.count()).select_from(base.where(*conditions).subquery())) or 0
    rows = (
        db.scalars(
            base.options(*_EAGER)
            .where(*conditions)
            .order_by(Document.uploaded_at.desc(), Document.id.desc())
            .offset((page - 1) * limit)
            .limit(limit)
        )
        .unique()
        .all()
    )
    return DocumentPage(
        items=[DocumentOut.model_validate(d) for d in rows],
        total=total,
        page=page,
        limit=limit,
        pages=math.ceil(total / limit) if total else 0,
    )


def document_counts(
    db: Session, *, supplier_id: int | None = None, quality_issue_id: int | None = None
) -> DocumentCounts:
    """One aggregate query (no per-row work) for the "Documents: 6, Processed: 5" summaries."""
    conditions = [Document.status == DocumentStatus.ACTIVE.value]
    if supplier_id is not None:
        conditions.append(Document.supplier_id == supplier_id)
    if quality_issue_id is not None:
        conditions.append(Document.quality_issue_id == quality_issue_id)
    status_col = Document.processing_status
    row = db.execute(
        select(
            func.count(),
            func.count().filter(status_col == ProcessingStatus.COMPLETED.value),
            func.count().filter(
                status_col.in_([ProcessingStatus.PENDING.value, ProcessingStatus.PROCESSING.value])
            ),
            func.count().filter(status_col == ProcessingStatus.FAILED.value),
        ).where(*conditions)
    ).one()
    return DocumentCounts(total=row[0], processed=row[1], processing=row[2], failed=row[3])


# --- associations --------------------------------------------------------------------------


def _resolve_associations(
    db: Session, user: User, supplier_id: int | None, quality_issue_id: int | None
) -> tuple[int | None, QualityIssue | None]:
    """Validate the supplier / issue a document is attached to and check the user may attach to them.

    An issue implies its supplier, so a document on an issue always carries that supplier id
    (which is what supplier users are scoped by).
    """
    issue = None
    if quality_issue_id is not None:
        issue = db.scalars(
            select(QualityIssue).options(joinedload(QualityIssue.supplier)).where(QualityIssue.id == quality_issue_id)
        ).first()
        if issue is None or not permissions.can_view_issue(user, issue):
            raise NotFoundError("Quality issue not found.")
        if supplier_id is not None and supplier_id != issue.supplier_id:
            raise BadRequestError("The quality issue belongs to a different supplier.")
        supplier_id = issue.supplier_id
    elif supplier_id is not None:
        supplier = db.get(Supplier, supplier_id)
        if supplier is None or (
            permissions.is_supplier_user(user) and user.supplier_id != supplier.id
        ):
            raise NotFoundError("Supplier not found.")

    if permissions.is_supplier_user(user) and supplier_id is None:
        supplier_id = user.supplier_id  # supplier users always upload on behalf of their own supplier
    if not permissions.can_upload_document(user, supplier_id, issue):
        raise ForbiddenError("You do not have permission to add documents here.")
    return supplier_id, issue


# --- writes ----------------------------------------------------------------------------------


def _next_document_number(db: Session) -> str:
    return f"DOC-{db.scalar(document_number_seq.next_value()):06d}"


def create_document(
    db: Session,
    user: User,
    upload: UploadFile,
    *,
    supplier_id: int | None,
    quality_issue_id: int | None,
    category: DocumentCategory | None,
    description: str | None,
) -> Document:
    """Validate, store and register an uploaded file. Processing is scheduled by the caller."""
    logger.info("Upload started: user=%s", user.id)
    supplier_id, _issue = _resolve_associations(db, user, supplier_id, quality_issue_id)

    header = upload.file.read(file_types.HEADER_BYTES)
    upload.file.seek(0)
    try:
        validated = file_types.validate_header(upload.filename, upload.content_type, header)
    except ServiceError as exc:
        logger.warning("File validation failed: user=%s reason=%s", user.id, exc.detail)
        raise

    storage = get_storage()
    key = generate_storage_key(validated.spec.extension)
    try:
        stored = storage.save(key, upload.file, max_bytes=settings.max_upload_bytes)
    except FileTooLargeError:
        logger.warning("File validation failed: user=%s reason=too large", user.id)
        raise PayloadTooLargeError(
            f"The file is larger than the {settings.MAX_UPLOAD_SIZE_MB} MB upload limit."
        ) from None
    except StorageError:
        logger.exception("Storage failed while saving an upload")
        raise ServiceUnavailableError("The file could not be stored. Please try again.") from None

    try:
        _check_stored_file(validated.spec, key)
        document = Document(
            document_number=_next_document_number(db),
            file_name=validated.safe_name,
            original_file_name=validated.original_name,
            file_type=validated.spec.file_type.value,
            file_extension=validated.spec.extension,
            mime_type=validated.spec.mime_type,
            file_size=stored.size,
            checksum_sha256=stored.sha256,
            storage_key=key,
            storage_provider=storage.provider,
            document_category=(category or DocumentCategory.OTHER).value,
            description=(description or "").strip() or None,
            supplier_id=supplier_id,
            quality_issue_id=quality_issue_id,
            uploaded_by_id=user.id,
            status=DocumentStatus.ACTIVE.value,
            processing_status=ProcessingStatus.PENDING.value,
        )
        db.add(document)
        db.commit()
    except Exception as exc:
        db.rollback()
        storage.delete(key)  # never leave an orphaned file behind
        if isinstance(exc, ServiceError):
            logger.warning("File validation failed: user=%s reason=%s", user.id, exc.detail)
        raise
    logger.info(
        "Upload completed: %s type=%s size=%d by user=%s", document.document_number, document.file_type, stored.size, user.id
    )
    return _load(db, document.id)


def _check_stored_file(spec: file_types.FileSpec, key: str) -> None:
    """Hazard checks that need the whole file (zip bombs, macros, huge images)."""
    needs_check = spec.extension in ("xlsx", "docx") or spec.file_type == FileType.IMAGE
    if not needs_check:
        return
    with get_storage().materialize(key) as path:
        if spec.extension in ("xlsx", "docx"):
            file_types.check_office_archive(path, spec.extension)
        else:
            file_types.check_image_dimensions(path)


def update_document(db: Session, user: User, document_id: int, payload: DocumentUpdate) -> Document:
    document = get_document_model(db, user, document_id)
    if not permissions.can_manage_document(user, document):
        raise ForbiddenError("You do not have permission to edit this document.")
    changes = payload.changes()

    if "supplier_id" in changes or "quality_issue_id" in changes:
        new_supplier = changes.get("supplier_id", document.supplier_id)
        new_issue = changes.get("quality_issue_id", document.quality_issue_id)
        # Moving to a different supplier without naming an issue detaches the old issue.
        if "supplier_id" in changes and "quality_issue_id" not in changes and new_supplier != document.supplier_id:
            new_issue = None
        supplier_id, _ = _resolve_associations(db, user, new_supplier, new_issue)
        document.supplier_id = supplier_id
        document.quality_issue_id = new_issue
    if "description" in changes:
        document.description = (changes["description"] or "").strip() or None
    if changes.get("document_category") is not None:
        document.document_category = changes["document_category"].value
    db.commit()
    return _load(db, document.id)


def set_document_status(db: Session, user: User, document_id: int, new_status: DocumentStatus) -> Document:
    document = get_document_model(db, user, document_id)
    if not permissions.can_manage_document(user, document):
        raise ForbiddenError("You do not have permission to change this document.")
    if new_status == DocumentStatus.DELETED:
        raise BadRequestError("Use DELETE to delete a document.")
    if document.status != new_status.value:
        document.status = new_status.value
        document.archived_at = datetime.now(UTC) if new_status == DocumentStatus.ARCHIVED else None
        db.commit()
        logger.info("Document %s set to %s by user=%s", document.document_number, new_status.value, user.id)
    return _load(db, document.id)


def delete_document(db: Session, user: User, document_id: int) -> None:
    """Soft delete (admin only). The record, file and extraction are kept as quality evidence."""
    document = get_document_model(db, user, document_id)
    if not permissions.can_delete_document(user):
        raise ForbiddenError("Only an administrator can delete documents. You can archive it instead.")
    document.status = DocumentStatus.DELETED.value
    document.deleted_at = datetime.now(UTC)
    db.commit()
    logger.info("Document %s deleted (soft) by user=%s", document.document_number, user.id)


def request_reprocess(db: Session, user: User, document_id: int) -> Document:
    """Reset a document to PENDING; the caller then schedules the processing job."""
    document = get_document_model(db, user, document_id)
    if not permissions.can_manage_document(user, document):
        raise ForbiddenError("You do not have permission to reprocess this document.")
    if document.status != DocumentStatus.ACTIVE.value:
        raise ConflictError("Restore the document before processing it again.")
    # Atomic: only a finished (COMPLETED / FAILED) document can be queued again.
    result = db.execute(
        update(Document)
        .where(
            Document.id == document.id,
            Document.processing_status.in_([ProcessingStatus.COMPLETED.value, ProcessingStatus.FAILED.value]),
        )
        .values(processing_status=ProcessingStatus.PENDING.value, processing_error=None, processed_at=None)
    )
    db.commit()
    if result.rowcount == 0:
        raise ConflictError("The document is already being processed.")
    return _load(db, document.id)


# --- download and extraction -------------------------------------------------------------------

_INLINE_TYPES = frozenset({FileType.PDF.value, FileType.IMAGE.value})


def prepare_download(db: Session, user: User, document_id: int) -> Document:
    document = get_document_model(db, user, document_id)
    storage = get_storage()
    try:
        present = storage.exists(document.storage_key)
    except StorageError:
        present = False
    if not present:
        logger.error("Stored file missing for %s", document.document_number)
        raise NotFoundError("The original file is no longer available.")
    return document


def can_display_inline(document: Document) -> bool:
    return document.file_type in _INLINE_TYPES


def open_download(document: Document):
    try:
        return get_storage().iter_chunks(document.storage_key)
    except StorageObjectNotFound:
        raise NotFoundError("The original file is no longer available.") from None


def get_extraction(db: Session, user: User, document_id: int) -> DocumentExtractionOut:
    document = get_document_model(db, user, document_id)
    if document.processing_status in (ProcessingStatus.PENDING.value, ProcessingStatus.PROCESSING.value):
        raise ConflictError("The document is still being processed.")
    if document.processing_status == ProcessingStatus.FAILED.value:
        raise ConflictError(document.processing_error or "Processing failed for this document.")
    extraction = db.scalars(
        select(DocumentExtraction).where(DocumentExtraction.document_id == document.id)
    ).first()
    if extraction is None:
        raise NotFoundError("No extracted content is available for this document.")
    return build_normalized_extraction(document, extraction)


def build_normalized_extraction(document: Document, extraction: DocumentExtraction) -> DocumentExtractionOut:
    """Assemble the stable, normalised view of an extraction (also what Phase 4 should read)."""
    data = extraction.structured_data or {}
    return DocumentExtractionOut(
        document_id=document.id,
        document_number=document.document_number,
        document_type=FileType(document.file_type),
        file_name=document.file_name,
        extraction_method=extraction.extraction_method,
        full_text=extraction.extracted_text or "",
        pages=data.get("pages", []),
        sheets=data.get("sheets", []),
        tables=data.get("tables", []),
        paragraphs=data.get("paragraphs", []),
        structured_data=data.get("details", {}),
        metadata=ExtractionMetadata(
            page_count=extraction.page_count,
            sheet_count=extraction.sheet_count,
            character_count=extraction.character_count,
            ocr_used=extraction.ocr_used,
            ocr_confidence=extraction.ocr_confidence,
            details=data.get("metadata", {}),
        ),
        warnings=data.get("warnings", []),
        schema_version=data.get("schema_version", SCHEMA_VERSION),
        processing_started_at=extraction.processing_started_at,
        processing_completed_at=extraction.processing_completed_at,
    )
