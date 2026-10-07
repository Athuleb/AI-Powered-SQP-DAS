"""Processor interface and the errors processors raise."""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import ClassVar

from app.models.enums import FileType
from app.services.documents.extraction import ExtractionResult

GENERIC_FAILURE_MESSAGE = (
    "The document could not be processed. Please try again or upload another copy."
)


class DocumentProcessingError(Exception):
    """A processing failure with a message that is safe to show to the user.

    Anything that is *not* one of these (a bug, a library crash) is logged in full on the
    server and replaced by `GENERIC_FAILURE_MESSAGE` before it reaches the database or the app.
    """

    user_message = GENERIC_FAILURE_MESSAGE

    def __init__(self, user_message: str | None = None):
        super().__init__(user_message or self.user_message)
        if user_message:
            self.user_message = user_message


class CorruptDocumentError(DocumentProcessingError):
    user_message = "The file appears to be damaged or is not a valid document of this type."


class PasswordProtectedError(DocumentProcessingError):
    user_message = "The document is password-protected. Upload an unprotected copy."


class OCRUnavailableError(DocumentProcessingError):
    user_message = "Text recognition (OCR) is not available on the server right now."


class DocumentProcessor(ABC):
    """Turns one stored file into an `ExtractionResult`. One class per file family."""

    file_types: ClassVar[tuple[FileType, ...]] = ()

    @abstractmethod
    def extract(self, path: Path, *, extension: str) -> ExtractionResult:
        """Read `path` (never modify or execute it) and return the normalised content."""


def guard_office_archive(path, extension: str) -> None:
    """Run the zip-bomb / macro check, reporting hazards as safe processing errors."""
    from app.core.errors import ServiceError
    from app.services.documents.file_types import check_office_archive

    try:
        check_office_archive(path, extension)
    except ServiceError as exc:
        raise DocumentProcessingError(exc.detail) from exc
