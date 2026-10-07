"""Which files may be uploaded, and how to tell what a file really is.

The extension, the declared MIME type and the file's own signature ("magic bytes")
must all agree. The client's word is never enough: a renamed executable is rejected
because its content is not a PDF / image / spreadsheet, whatever it is called.
"""

import re
import unicodedata
import zipfile
from dataclasses import dataclass
from pathlib import Path

from app.core.config import settings
from app.core.errors import BadRequestError, UnsupportedMediaTypeError
from app.models.enums import FileType


@dataclass(frozen=True)
class FileSpec:
    extension: str
    file_type: FileType
    mime_type: str  # canonical type stored with the document (decided by the server)
    accepted_mimes: frozenset[str]  # what a client may declare for this extension
    label: str


_XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
_DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
_JPEG = frozenset({"image/jpeg", "image/jpg", "image/pjpeg"})

FILE_SPECS: dict[str, FileSpec] = {
    spec.extension: spec
    for spec in (
        FileSpec("pdf", FileType.PDF, "application/pdf", frozenset({"application/pdf", "application/x-pdf"}), "PDF"),
        FileSpec("xlsx", FileType.EXCEL, _XLSX_MIME, frozenset({_XLSX_MIME}), "Excel"),
        FileSpec(
            "xls",
            FileType.EXCEL,
            "application/vnd.ms-excel",
            frozenset(
                {"application/vnd.ms-excel", "application/msexcel", "application/x-msexcel", "application/x-ms-excel"}
            ),
            "Excel (legacy)",
        ),
        FileSpec("docx", FileType.WORD, _DOCX_MIME, frozenset({_DOCX_MIME}), "Word"),
        FileSpec("jpg", FileType.IMAGE, "image/jpeg", _JPEG, "Image"),
        FileSpec("jpeg", FileType.IMAGE, "image/jpeg", _JPEG, "Image"),
        FileSpec("png", FileType.IMAGE, "image/png", frozenset({"image/png"}), "Image"),
        FileSpec(
            "csv",
            FileType.CSV,
            "text/csv",
            frozenset(
                {
                    "text/csv",
                    "application/csv",
                    "text/plain",
                    "text/comma-separated-values",
                    "application/vnd.ms-excel",  # Windows often labels CSV this way
                }
            ),
            "CSV",
        ),
    )
}

# Clients (especially mobile pickers) often cannot tell the type; the content then decides.
GENERIC_MIMES = frozenset({"", "application/octet-stream", "binary/octet-stream", "application/unknown"})

# Named explicitly so the error message is clear; anything else not in FILE_SPECS is rejected anyway.
DANGEROUS_EXTENSIONS = frozenset(
    {
        "exe", "bat", "cmd", "com", "scr", "msi", "dll", "sys", "so", "dylib", "bin", "app",
        "sh", "bash", "zsh", "csh", "ps1", "psm1", "vbs", "vbe", "wsf", "wsh", "js", "mjs", "jse",
        "jar", "class", "py", "pyc", "pl", "rb", "php", "phtml", "asp", "aspx", "jsp", "cgi",
        "apk", "ipa", "dmg", "pkg", "deb", "rpm", "iso", "lnk", "reg", "hta", "cpl", "gadget",
        "docm", "xlsm", "pptm", "xlam", "dotm", "html", "htm", "svg", "xml",
    }
)  # fmt: skip

# Start of common executable formats: MZ (Windows), ELF, shebang, Mach-O (+ universal/Java class).
_EXECUTABLE_SIGNATURES = (
    b"MZ",
    b"\x7fELF",
    b"#!",
    b"\xfe\xed\xfa\xce",
    b"\xfe\xed\xfa\xcf",
    b"\xce\xfa\xed\xfe",
    b"\xcf\xfa\xed\xfe",
    b"\xca\xfe\xba\xbe",
)

HEADER_BYTES = 8192  # how much of the file is inspected before it is accepted for storage

_ZIP_MAGIC = (b"PK\x03\x04", b"PK\x05\x06")
_OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
_JPEG_MAGIC = b"\xff\xd8\xff"

ALLOWED_EXTENSIONS = tuple(sorted(FILE_SPECS))


# --- file names ----------------------------------------------------------------------


def _strip_path_and_controls(name: str) -> str:
    name = unicodedata.normalize("NFC", name or "")
    name = re.split(r"[\\/]", name)[-1]  # keep only the last path component, "/" and "\" alike
    return "".join(ch for ch in name if unicodedata.category(ch)[0] != "C").strip()


def clean_original_name(name: str | None) -> str:
    """The name as the user's device had it, minus path components and control characters."""
    cleaned = _strip_path_and_controls(name or "").lstrip(".").strip()
    return cleaned[:255] or "document"


def sanitize_file_name(name: str | None, *, max_length: int = 150) -> str:
    """A conservative display / download name: letters, digits, space, ``._-()`` only."""
    cleaned = _strip_path_and_controls(name or "").lstrip(".")
    stem, dot, ext = cleaned.rpartition(".")
    if not dot:
        stem, ext = cleaned, ""
    stem = re.sub(r"[^\w .()\-]", "_", stem, flags=re.UNICODE)
    stem = re.sub(r"[ _]{2,}", " ", stem).strip(" ._") or "document"
    ext = re.sub(r"[^A-Za-z0-9]", "", ext).lower()[:10]
    stem = stem[: max(1, max_length - len(ext) - 1)]
    return f"{stem}.{ext}" if ext else stem


def extension_of(name: str) -> str:
    return Path(name).suffix.lower().lstrip(".")


# --- validation ----------------------------------------------------------------------


@dataclass(frozen=True)
class ValidatedFile:
    spec: FileSpec
    original_name: str
    safe_name: str


def _looks_executable(header: bytes) -> bool:
    return header.startswith(_EXECUTABLE_SIGNATURES)


def _looks_like_text(header: bytes) -> bool:
    if b"\x00" in header:
        return False
    controls = sum(1 for b in header if b < 9 or 13 < b < 32)
    return controls <= max(1, len(header) // 50)


def _signature_matches(spec: FileSpec, header: bytes) -> bool:
    ext = spec.extension
    if ext == "pdf":
        return b"%PDF-" in header[:1024]
    if ext in ("xlsx", "docx"):
        return header.startswith(_ZIP_MAGIC)
    if ext == "xls":
        return header.startswith(_OLE_MAGIC)
    if ext in ("jpg", "jpeg"):
        return header.startswith(_JPEG_MAGIC)
    if ext == "png":
        return header.startswith(_PNG_MAGIC)
    if ext == "csv":
        return len(header) > 0 and _looks_like_text(header)
    return False


def validate_header(filename: str | None, declared_mime: str | None, header: bytes) -> ValidatedFile:
    """Check name, declared MIME type and the first bytes of an upload.

    Raises `UnsupportedMediaTypeError` (415) for a type that is not allowed or a
    file whose content does not match its extension, `BadRequestError` for an empty file.
    """
    original = clean_original_name(filename)
    extension = extension_of(original)
    allowed = ", ".join(f".{e}" for e in ALLOWED_EXTENSIONS)

    if not extension:
        raise UnsupportedMediaTypeError(f"The file has no extension. Allowed types: {allowed}.")
    if extension in DANGEROUS_EXTENSIONS:
        raise UnsupportedMediaTypeError(f".{extension} files are not allowed for security reasons.")
    spec = FILE_SPECS.get(extension)
    if spec is None:
        raise UnsupportedMediaTypeError(f".{extension} files are not supported. Allowed types: {allowed}.")

    if not header:
        raise BadRequestError("The uploaded file is empty.")
    if _looks_executable(header):
        raise UnsupportedMediaTypeError("Executable files are not allowed for security reasons.")

    mime = (declared_mime or "").split(";")[0].strip().lower()
    if mime not in GENERIC_MIMES and mime not in spec.accepted_mimes:
        raise UnsupportedMediaTypeError(
            f"The file type '{mime}' does not match a .{extension} file."
        )
    if not _signature_matches(spec, header):
        raise UnsupportedMediaTypeError(
            f"The file content is not a valid .{extension} file (it may have been renamed)."
        )
    return ValidatedFile(spec=spec, original_name=original, safe_name=sanitize_file_name(original))


# --- archive hazards -----------------------------------------------------------------

_MAX_ARCHIVE_ENTRIES = 20_000
_MACRO_MEMBERS = ("vbaproject.bin", "vbadata.xml")


def check_office_archive(path: Path, extension: str) -> None:
    """Reject .xlsx/.docx archives that are zip bombs or carry macros.

    Only *hazards* are rejected here. A file that is merely corrupt is let through
    so processing can mark it FAILED with a friendly message.
    """
    if not zipfile.is_zipfile(path):
        return
    try:
        with zipfile.ZipFile(path) as archive:
            infos = archive.infolist()
            if len(infos) > _MAX_ARCHIVE_ENTRIES:
                raise BadRequestError("The document contains too many internal parts and was rejected.")
            total = 0
            for info in infos:
                name = info.filename.lower()
                if name.startswith("/") or ".." in name.split("/"):
                    raise BadRequestError("The document contains unsafe internal paths and was rejected.")
                if name.rsplit("/", 1)[-1] in _MACRO_MEMBERS:
                    raise UnsupportedMediaTypeError("Documents containing macros are not allowed.")
                total += info.file_size
                if total > settings.max_archive_uncompressed_bytes:
                    raise BadRequestError("The document expands to an unreasonable size and was rejected.")
    except zipfile.BadZipFile:
        return


def check_image_dimensions(path: Path, max_pixels: int = 100_000_000) -> None:
    """Reject images whose declared size would need an absurd amount of memory (decompression bombs)."""
    try:
        from PIL import Image

        with Image.open(path) as image:
            width, height = image.size
    except Exception:
        return  # unreadable images are handled by processing, which marks them FAILED
    if width * height > max_pixels:
        raise BadRequestError("The image dimensions are too large.")
