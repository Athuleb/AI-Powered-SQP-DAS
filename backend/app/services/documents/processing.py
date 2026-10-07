"""DocumentProcessingService: stored file -> normalised extraction -> database.

    identify file type -> pick processor -> extract -> normalise -> save -> update status

Processing runs outside the request (FastAPI BackgroundTasks) in its own database
session, so a big PDF or an OCR run never blocks the mobile app's upload request.
A document can never stay in PROCESSING forever: every outcome (success, known
failure, unexpected crash) sets a final status, and `recover_interrupted_jobs()`
fails anything left over by a server restart.
"""

import logging
from collections.abc import Callable
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.database.connection import SessionLocal
from app.models.document import Document, DocumentExtraction
from app.models.enums import DocumentStatus, FileType, ProcessingStatus
from app.services.documents.extraction import ExtractionResult
from app.services.documents.processors import (
    CSVProcessor,
    DocumentProcessingError,
    DocumentProcessor,
    ExcelProcessor,
    ImageProcessor,
    PDFProcessor,
    WordProcessor,
)
from app.services.documents.processors.base import GENERIC_FAILURE_MESSAGE
from app.services.storage import StorageError, StorageObjectNotFound, get_storage

logger = logging.getLogger("app.documents.processing")

INTERRUPTED_MESSAGE = "Processing was interrupted. Please reprocess the document."


class DocumentProcessingService:
    def __init__(self, session_factory: Callable[[], Session] = SessionLocal):
        self._session_factory = session_factory
        self._processors: dict[FileType, DocumentProcessor] = {}
        for processor in (PDFProcessor(), ExcelProcessor(), WordProcessor(), ImageProcessor(), CSVProcessor()):
            for file_type in processor.file_types:
                self._processors[file_type] = processor

    def processor_for(self, file_type: str) -> DocumentProcessor:
        try:
            return self._processors[FileType(file_type)]
        except (KeyError, ValueError) as exc:
            raise DocumentProcessingError("This file type cannot be processed.") from exc

    # --- the job -----------------------------------------------------------------------

    def process(self, document_id: int) -> None:
        """Process one document end to end. Never raises: failures are recorded on the document."""
        with self._session_factory() as db:
            claimed = self._claim(db, document_id)
            if claimed is None:
                logger.info("Document %s was not processed (already running or no longer pending)", document_id)
                return
            number, storage_key, file_type, extension = claimed
            started = datetime.now(UTC)
            logger.info("Processing started: %s (%s)", number, file_type)
            try:
                processor = self.processor_for(file_type)
                with get_storage().materialize(storage_key) as path:
                    result = processor.extract(path, extension=extension)
                self._save_success(db, document_id, result, started)
                logger.info(
                    "Processing completed: %s method=%s ocr_used=%s chars=%d",
                    number,
                    result.method,
                    result.ocr_used,
                    len(result.full_text),
                )
                if result.ocr_used:
                    logger.info("OCR used for %s", number)
            except DocumentProcessingError as exc:
                logger.warning("Processing failed: %s - %s", number, exc.user_message)
                self._save_failure(db, document_id, exc.user_message, started)
            except StorageObjectNotFound:
                logger.error("Processing failed: %s - stored file is missing", number)
                self._save_failure(db, document_id, "The stored file could not be found.", started)
            except StorageError:
                logger.exception("Processing failed: %s - storage error", number)
                self._save_failure(db, document_id, GENERIC_FAILURE_MESSAGE, started)
            except Exception:
                # A bug or a library crash. The full traceback goes to the server log only.
                logger.exception("Processing failed: %s - unexpected error", number)
                self._save_failure(db, document_id, GENERIC_FAILURE_MESSAGE, started)

    # --- state transitions ---------------------------------------------------------------

    @staticmethod
    def _claim(db: Session, document_id: int) -> tuple[str, str, str, str] | None:
        """Atomically move PENDING -> PROCESSING so a document is never processed twice at once."""
        row = db.execute(
            update(Document)
            .where(
                Document.id == document_id,
                Document.processing_status == ProcessingStatus.PENDING.value,
                Document.status != DocumentStatus.DELETED.value,
            )
            .values(
                processing_status=ProcessingStatus.PROCESSING.value,
                processing_error=None,
                processing_attempts=Document.processing_attempts + 1,
            )
            .returning(Document.document_number, Document.storage_key, Document.file_type, Document.file_extension)
        ).first()
        db.commit()
        return tuple(row) if row else None  # type: ignore[return-value]

    @staticmethod
    def _extraction_row(db: Session, document_id: int) -> DocumentExtraction:
        row = db.scalars(
            select(DocumentExtraction).where(DocumentExtraction.document_id == document_id)
        ).first()
        if row is None:  # one row per document: reprocessing replaces it instead of adding another
            row = DocumentExtraction(document_id=document_id)
            db.add(row)
        return row

    def _save_success(self, db: Session, document_id: int, result: ExtractionResult, started: datetime) -> None:
        now = datetime.now(UTC)
        extraction = self._extraction_row(db, document_id)
        extraction.extraction_method = result.method
        extraction.extracted_text = result.full_text
        extraction.structured_data = result.to_structured_data()
        extraction.page_count = result.page_count
        extraction.sheet_count = result.sheet_count
        extraction.character_count = len(result.full_text)
        extraction.ocr_used = result.ocr_used
        extraction.ocr_confidence = result.ocr_confidence
        extraction.processing_started_at = started
        extraction.processing_completed_at = now
        extraction.processing_error = None
        db.execute(
            update(Document)
            .where(Document.id == document_id)
            .values(processing_status=ProcessingStatus.COMPLETED.value, processing_error=None, processed_at=now)
        )
        db.commit()

    def _save_failure(self, db: Session, document_id: int, message: str, started: datetime) -> None:
        db.rollback()
        now = datetime.now(UTC)
        extraction = self._extraction_row(db, document_id)
        extraction.extraction_method = None  # old content must not outlive a failed reprocess
        extraction.extracted_text = None
        extraction.structured_data = None
        extraction.page_count = None
        extraction.sheet_count = None
        extraction.character_count = 0
        extraction.ocr_used = False
        extraction.ocr_confidence = None
        extraction.processing_started_at = started
        extraction.processing_completed_at = now
        extraction.processing_error = message
        db.execute(
            update(Document)
            .where(Document.id == document_id)
            .values(processing_status=ProcessingStatus.FAILED.value, processing_error=message[:500], processed_at=None)
        )
        db.commit()

    # --- housekeeping ----------------------------------------------------------------------

    def recover_interrupted_jobs(self) -> int:
        """Fail documents left PENDING / PROCESSING by a previous server run.

        Jobs run inside the API process, so when it starts nothing can legitimately be
        in those states yet. Users can reprocess the documents from the app.
        """
        with self._session_factory() as db:
            result = db.execute(
                update(Document)
                .where(
                    Document.processing_status.in_(
                        [ProcessingStatus.PENDING.value, ProcessingStatus.PROCESSING.value]
                    )
                )
                .values(processing_status=ProcessingStatus.FAILED.value, processing_error=INTERRUPTED_MESSAGE)
            )
            db.commit()
            count = result.rowcount or 0
        if count:
            logger.warning("Marked %d interrupted document(s) as FAILED", count)
        return count


_service: DocumentProcessingService | None = None


def get_processing_service() -> DocumentProcessingService:
    global _service
    if _service is None:
        _service = DocumentProcessingService()
    return _service


def run_processing_job(document_id: int) -> None:
    """Entry point handed to FastAPI BackgroundTasks."""
    get_processing_service().process(document_id)
