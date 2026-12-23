from datetime import date, datetime
from typing import ClassVar

from pydantic import Field, model_validator

from app.models.enums import IssueSeverity, IssueStatus
from app.schemas.base import CamelModel, PartialUpdateModel
from app.schemas.document import DocumentCounts
from app.schemas.types import text


class QualityIssueCreate(CamelModel):
    supplier_id: int
    title: text(200, required=True)
    description: text(5000, required=True)
    part_number: text(40, required=True)
    part_name: text(160, required=True)
    defect_type: text(160, required=True)
    severity: IssueSeverity = IssueSeverity.MEDIUM
    drawing_number: text(60) | None = None
    material: text(120) | None = None
    quantity_inspected: int | None = Field(default=None, ge=0)
    quantity_affected: int | None = Field(default=None, ge=0)
    reported_date: date | None = None  # defaults to today
    due_date: date | None = None
    # Managers/admins may assign on creation; an engineer's own issues are
    # assigned to themselves automatically.
    assigned_engineer_id: int | None = None

    @model_validator(mode="after")
    def check_dates_and_quantities(self) -> "QualityIssueCreate":
        _check_dates(self.reported_date, self.due_date)
        _check_quantities(self.quantity_inspected, self.quantity_affected)
        return self


class QualityIssueUpdate(PartialUpdateModel):
    """Partial update of an issue's descriptive fields.

    The supplier cannot be changed after creation, and status / assignment have
    their own endpoints because they follow different permission rules.
    """

    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {"title", "description", "part_number", "part_name", "defect_type", "severity", "reported_date"}
    )

    title: text(200, required=True) | None = None
    description: text(5000, required=True) | None = None
    part_number: text(40, required=True) | None = None
    part_name: text(160, required=True) | None = None
    defect_type: text(160, required=True) | None = None
    severity: IssueSeverity | None = None
    drawing_number: text(60) | None = None
    material: text(120) | None = None
    quantity_inspected: int | None = Field(default=None, ge=0)
    quantity_affected: int | None = Field(default=None, ge=0)
    reported_date: date | None = None
    due_date: date | None = None

    @model_validator(mode="after")
    def check_dates_and_quantities(self) -> "QualityIssueUpdate":
        _check_dates(self.reported_date, self.due_date)
        _check_quantities(self.quantity_inspected, self.quantity_affected)
        return self


class QualityIssueStatusUpdate(CamelModel):
    status: IssueStatus


class QualityIssueAssign(CamelModel):
    # null un-assigns the issue.
    assigned_engineer_id: int | None = None


class IssuePermissions(CamelModel):
    """What the *current user* may do with this issue (computed by the backend)."""

    can_edit: bool
    can_change_status: bool
    can_assign: bool


class QualityIssueOut(CamelModel):
    id: int
    issue_number: str
    supplier_id: int
    supplier_name: str
    title: str
    description: str
    part_number: str
    part_name: str
    drawing_number: str | None = None
    material: str | None = None
    defect_type: str
    quantity_inspected: int | None = None
    quantity_affected: int | None = None
    severity: IssueSeverity
    status: IssueStatus
    reported_date: date
    due_date: date | None = None
    assigned_engineer_id: int | None = None
    assigned_engineer_name: str | None = None
    created_by_id: int | None = None
    created_by_name: str | None = None
    updated_by_id: int | None = None
    updated_by_name: str | None = None
    created_at: datetime
    updated_at: datetime


class QualityIssueDetailOut(QualityIssueOut):
    allowed_statuses: list[IssueStatus] = []
    permissions: IssuePermissions
    document_counts: DocumentCounts = DocumentCounts()


class QualityIssuePage(CamelModel):
    items: list[QualityIssueOut]
    total: int
    page: int
    limit: int
    pages: int


def _check_dates(reported: date | None, due: date | None) -> None:
    if reported and due and due < reported:
        raise ValueError("dueDate cannot be earlier than reportedDate.")


def _check_quantities(inspected: int | None, affected: int | None) -> None:
    if inspected is not None and affected is not None and affected > inspected:
        raise ValueError("quantityAffected cannot exceed quantityInspected.")
