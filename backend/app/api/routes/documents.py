from urllib.parse import quote

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Query, UploadFile, status
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_admin
from app.core.errors import BadRequestError
from app.database.connection import get_db
from app.models.enums import DocumentCategory, DocumentStatus, FileType, ProcessingStatus
from app.models.user import User
from app.schemas.document import (
    DocumentDetailOut,
    DocumentExtractionOut,
    DocumentOptions,
    DocumentPage,
    DocumentStatusUpdate,
    DocumentUpdate,
)
from app.services.documents import document_service
from app.services.documents.processing import run_processing_job

router = APIRouter(prefix="/documents", tags=["Documents"])

_ERRORS = {
    401: {"description": "Not signed in, or the token is invalid / expired"},
    403: {"description": "Your role may not do this"},
    404: {"description": "Document not found (or not visible to you)"},
}


def _optional_int(value: str | None, name: str) -> int | None:
    """Multipart forms send everything as text; an empty field means "not provided"."""
    if value is None or not value.strip():
        return None
    try:
        return int(value)
    except ValueError:
        raise BadRequestError(f"{name} must be a number.") from None


def _optional_category(value: str | None) -> DocumentCategory | None:
    if value is None or not value.strip():
        return None
    try:
        return DocumentCategory(value.strip().upper())
    except ValueError:
        raise BadRequestError("document_category is not a valid category.") from None


@router.get(
    "/options",
    response_model=DocumentOptions,
    summary="Categories, file types and limits",
    description="Everything a client needs to build the upload form and filters (categories, "
    "allowed extensions, maximum size). Clients should use this instead of hard-coding the values.",
    responses={401: _ERRORS[401]},
)
def get_document_options(_: User = Depends(get_current_user)):
    return document_service.get_options()


@router.get(
    "",
    response_model=DocumentPage,
    summary="List documents (paginated, filterable)",
    description=(
        "Newest first. Archived documents are hidden unless `status=ARCHIVED`; deleted ones never "
        "appear. Supplier users only ever see documents of their own supplier. `search` matches "
        "document number, file name, description, supplier name and issue number (metadata only - "
        "the extracted content is not searched)."
    ),
    responses={401: _ERRORS[401]},
)
def list_documents(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    supplier_id: int | None = None,
    quality_issue_id: int | None = None,
    category: DocumentCategory | None = None,
    file_type: FileType | None = None,
    processing_status: ProcessingStatus | None = None,
    status_filter: DocumentStatus | None = Query(None, alias="status"),
    search: str | None = Query(None, max_length=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return document_service.list_documents(
        db,
        user,
        page=page,
        limit=limit,
        supplier_id=supplier_id,
        quality_issue_id=quality_issue_id,
        category=category,
        file_type=file_type,
        processing_status=processing_status,
        status=status_filter,
        search=search,
    )


@router.post(
    "/upload",
    response_model=DocumentDetailOut,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a document (multipart)",
    description=(
        "`multipart/form-data` with fields: `file` (required), and optional `supplier_id`, "
        "`quality_issue_id`, `document_category` (see `GET /documents/options`) and `description`.\n\n"
        "Allowed types: PDF, XLSX, XLS, DOCX, JPG/JPEG, PNG, CSV, up to `MAX_UPLOAD_SIZE_MB`. The "
        "extension, MIME type and file content must agree. Executables and macro-enabled files are "
        "rejected.\n\n"
        "**Returns 201 as soon as the file is stored.** Text extraction then runs in the background: "
        "poll `GET /documents/{id}` until `processingStatus` is `COMPLETED` or `FAILED`.\n\n"
        "Roles: admin and quality manager can upload anywhere; a quality engineer to any supplier and "
        "to issues they may edit; a supplier user only to their own supplier."
    ),
    responses={
        **_ERRORS,
        400: {"description": "Empty file, or supplier / issue mismatch"},
        413: {"description": "File larger than the upload limit"},
        415: {"description": "Unsupported or unsafe file type, or content does not match the extension"},
    },
)
def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="The document to upload"),
    supplier_id: str | None = Form(None, description="Supplier the document belongs to"),
    quality_issue_id: str | None = Form(None, description="Quality issue the document supports"),
    document_category: str | None = Form(None, description="One of GET /documents/options categories"),
    description: str | None = Form(None, max_length=2000),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document = document_service.create_document(
        db,
        user,
        file,
        supplier_id=_optional_int(supplier_id, "supplier_id"),
        quality_issue_id=_optional_int(quality_issue_id, "quality_issue_id"),
        category=_optional_category(document_category),
        description=description,
    )
    background_tasks.add_task(run_processing_job, document.id)
    return document_service.to_detail(document, user)


@router.get(
    "/{document_id}",
    response_model=DocumentDetailOut,
    summary="Document details and processing status",
    responses=_ERRORS,
)
def get_document(document_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return document_service.get_document(db, user, document_id)


@router.patch(
    "/{document_id}",
    response_model=DocumentDetailOut,
    summary="Edit document metadata",
    description="Change description, category or the supplier / issue a document is attached to. "
    "The stored file itself is never modified.",
    responses=_ERRORS,
)
def update_document(
    document_id: int,
    payload: DocumentUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document = document_service.update_document(db, user, document_id, payload)
    return document_service.to_detail(document, user)


@router.patch(
    "/{document_id}/status",
    response_model=DocumentDetailOut,
    summary="Archive or restore a document",
    description="`ARCHIVED` hides the document from default lists but keeps it (and its file) as "
    "evidence; `ACTIVE` restores it.",
    responses={**_ERRORS, 400: {"description": "DELETED is not accepted here; use DELETE"}},
)
def update_document_status(
    document_id: int,
    payload: DocumentStatusUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document = document_service.set_document_status(db, user, document_id, payload.status)
    return document_service.to_detail(document, user)


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a document (admin only, soft delete)",
    description="Marks the document deleted so it disappears everywhere. The record, stored file and "
    "extraction are retained for auditability; managers should use archive instead.",
    responses=_ERRORS,
)
def delete_document(document_id: int, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    document_service.delete_document(db, user, document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{document_id}/process",
    response_model=DocumentDetailOut,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Process a document again",
    description="Queues a finished (COMPLETED or FAILED) document for extraction again. The previous "
    "extraction is replaced when the new one completes. Returns 202 immediately.",
    responses={**_ERRORS, 409: {"description": "Already being processed, or the document is archived"}},
)
def reprocess_document(
    document_id: int,
    background_tasks: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document = document_service.request_reprocess(db, user, document_id)
    background_tasks.add_task(run_processing_job, document.id)
    return document_service.to_detail(document, user)


@router.get(
    "/{document_id}/extraction",
    response_model=DocumentExtractionOut,
    summary="Extracted content",
    description="The normalised extraction (text, pages, sheets, tables, OCR flag). This is raw extracted "
    "content, not an AI interpretation. `409` while the document is still processing or if it failed.",
    responses={**_ERRORS, 409: {"description": "Not processed yet, or processing failed"}},
)
def get_document_extraction(
    document_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return document_service.get_extraction(db, user, document_id)


@router.get(
    "/{document_id}/download",
    summary="Download or view the original file",
    description="Streams the original file after checking authentication and authorisation. The storage "
    "location is never exposed. `disposition=inline` lets PDFs and images display in place; every other "
    "type is always sent as an attachment.",
    responses={
        **_ERRORS,
        200: {"content": {"application/octet-stream": {}}, "description": "The file content"},
    },
)
def download_document(
    document_id: int,
    disposition: str = Query("attachment", pattern="^(attachment|inline)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    document = document_service.prepare_download(db, user, document_id)
    use_inline = disposition == "inline" and document_service.can_display_inline(document)
    # Filename is already sanitised; RFC 5987 encoding keeps non-ASCII names intact.
    ascii_name = document.file_name.encode("ascii", "replace").decode().replace("?", "_").replace('"', "")
    content_disposition = (
        f"{'inline' if use_inline else 'attachment'}; filename=\"{ascii_name}\"; "
        f"filename*=UTF-8''{quote(document.file_name)}"
    )
    return StreamingResponse(
        document_service.open_download(document),
        media_type=document.mime_type,
        headers={
            "Content-Disposition": content_disposition,
            "Content-Length": str(document.file_size),
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
    )
