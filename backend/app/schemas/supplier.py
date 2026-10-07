from datetime import datetime
from typing import ClassVar

from pydantic import Field

from app.models.enums import SupplierStatus
from app.schemas.base import CamelModel, PartialUpdateModel
from app.schemas.document import DocumentCounts
from app.schemas.quality_issue import QualityIssueOut
from app.schemas.types import Email, text


class SupplierCreate(CamelModel):
    # Optional: generated as SUP-NNN when omitted.
    supplier_code: text(20, required=True) | None = None
    name: text(160, required=True)
    company_name: text(200) | None = None
    contact_person: text(120) | None = None
    email: Email | None = None
    phone: text(40) | None = None
    address: text(255) | None = None
    city: text(100) | None = None
    state: text(100) | None = None
    country: text(100) | None = None
    quality_rating: int | None = Field(default=None, ge=0, le=100)
    status: SupplierStatus = SupplierStatus.ACTIVE


class SupplierUpdate(PartialUpdateModel):
    """Partial update; omitted fields are left unchanged. Status has its own endpoint."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"supplier_code", "name"})

    supplier_code: text(20, required=True) | None = None
    name: text(160, required=True) | None = None
    company_name: text(200) | None = None
    contact_person: text(120) | None = None
    email: Email | None = None
    phone: text(40) | None = None
    address: text(255) | None = None
    city: text(100) | None = None
    state: text(100) | None = None
    country: text(100) | None = None
    quality_rating: int | None = Field(default=None, ge=0, le=100)


class SupplierStatusUpdate(CamelModel):
    status: SupplierStatus


class SupplierOut(CamelModel):
    id: int
    supplier_code: str
    name: str
    company_name: str | None = None
    contact_person: str | None = None
    email: str | None = None
    phone: str | None = None
    address: str | None = None
    city: str | None = None
    state: str | None = None
    country: str | None = None
    location: str = ""
    quality_rating: int | None = None
    status: SupplierStatus
    created_at: datetime
    updated_at: datetime
    # Issue counters: open = not CLOSED / REJECTED.
    total_issues: int = 0
    open_issues: int = 0
    closed_issues: int = 0


class SupplierDetailOut(SupplierOut):
    recent_issues: list[QualityIssueOut] = []
    document_counts: DocumentCounts = DocumentCounts()
