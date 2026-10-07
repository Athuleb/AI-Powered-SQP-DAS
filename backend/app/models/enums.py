"""Controlled vocabularies shared by models, schemas and services.

Values are stored as plain strings in PostgreSQL (not native ENUM types), so
adding a value in a later phase is a code change rather than a schema migration.
"""

from enum import StrEnum


class Role(StrEnum):
    ADMIN = "ADMIN"
    QUALITY_MANAGER = "QUALITY_MANAGER"
    QUALITY_ENGINEER = "QUALITY_ENGINEER"
    SUPPLIER_USER = "SUPPLIER_USER"


class SupplierStatus(StrEnum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    SUSPENDED = "SUSPENDED"


class IssueSeverity(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class IssueStatus(StrEnum):
    OPEN = "OPEN"
    UNDER_REVIEW = "UNDER_REVIEW"
    CONTAINMENT = "CONTAINMENT"
    CORRECTIVE_ACTION = "CORRECTIVE_ACTION"
    VERIFICATION = "VERIFICATION"
    CLOSED = "CLOSED"
    REJECTED = "REJECTED"


class DocumentCategory(StrEnum):
    """Controlled vocabulary for what a document is. Exposed to clients by
    `GET /api/documents/options`, so apps never hard-code the list."""

    QUALITY_REPORT = "QUALITY_REPORT"
    INSPECTION_REPORT = "INSPECTION_REPORT"
    SUPPLIER_REPORT = "SUPPLIER_REPORT"
    DRAWING = "DRAWING"
    SPECIFICATION = "SPECIFICATION"
    TEST_REPORT = "TEST_REPORT"
    COA = "COA"
    CERTIFICATE = "CERTIFICATE"
    NCR = "NCR"
    CUSTOMER_COMPLAINT = "CUSTOMER_COMPLAINT"
    CORRECTIVE_ACTION = "CORRECTIVE_ACTION"
    AUDIT_REPORT = "AUDIT_REPORT"
    PHOTOS = "PHOTOS"
    OTHER = "OTHER"


class DocumentStatus(StrEnum):
    """Lifecycle of the record (separate from whether its text was extracted)."""

    ACTIVE = "ACTIVE"
    ARCHIVED = "ARCHIVED"  # hidden from default lists, kept as evidence, can be restored
    DELETED = "DELETED"  # soft delete (admin only); the record and file are retained


class ProcessingStatus(StrEnum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class FileType(StrEnum):
    """Family of file a document belongs to; chooses the processor."""

    PDF = "PDF"
    EXCEL = "EXCEL"
    WORD = "WORD"
    IMAGE = "IMAGE"
    CSV = "CSV"
