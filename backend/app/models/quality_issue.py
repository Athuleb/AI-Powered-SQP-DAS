from datetime import date

from sqlalchemy import Date, ForeignKey, Integer, Sequence, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.enums import IssueSeverity, IssueStatus
from app.models.mixins import TimestampMixin

# Source of the running number in issue numbers (QIR-2026-001). A database
# sequence is used so concurrent requests can never be issued the same number.
issue_number_seq = Sequence("issue_number_seq", metadata=Base.metadata)


class QualityIssue(TimestampMixin, Base):
    __tablename__ = "quality_issues"

    id: Mapped[int] = mapped_column(primary_key=True)
    issue_number: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)

    part_number: Mapped[str] = mapped_column(String(40))
    part_name: Mapped[str] = mapped_column(String(160))
    drawing_number: Mapped[str | None] = mapped_column(String(60))
    material: Mapped[str | None] = mapped_column(String(120))
    defect_type: Mapped[str] = mapped_column(String(160))
    quantity_inspected: Mapped[int | None] = mapped_column(Integer)
    quantity_affected: Mapped[int | None] = mapped_column(Integer)

    severity: Mapped[str] = mapped_column(String(10), default=IssueSeverity.MEDIUM.value, index=True)
    status: Mapped[str] = mapped_column(String(20), default=IssueStatus.OPEN.value, index=True)

    reported_date: Mapped[date] = mapped_column(Date)
    due_date: Mapped[date | None] = mapped_column(Date)

    assigned_engineer_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL", name="fk_quality_issues_assigned_engineer_id_users"),
        index=True,
    )
    # Nullable so a development reset can remove a demo user without deleting the issue.
    created_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL", name="fk_quality_issues_created_by_id_users")
    )
    updated_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL", name="fk_quality_issues_updated_by_id_users")
    )

    supplier: Mapped["Supplier"] = relationship(back_populates="issues")  # noqa: F821
    assigned_engineer: Mapped["User | None"] = relationship(foreign_keys=[assigned_engineer_id])  # noqa: F821
    created_by: Mapped["User | None"] = relationship(foreign_keys=[created_by_id])  # noqa: F821
    updated_by: Mapped["User | None"] = relationship(foreign_keys=[updated_by_id])  # noqa: F821

    # Flattened names for API responses (avoids nested objects and circular serialisation).
    @property
    def supplier_name(self) -> str:
        return self.supplier.name

    @property
    def assigned_engineer_name(self) -> str | None:
        return self.assigned_engineer.full_name if self.assigned_engineer else None

    @property
    def created_by_name(self) -> str | None:
        return self.created_by.full_name if self.created_by else None

    @property
    def updated_by_name(self) -> str | None:
        return self.updated_by.full_name if self.updated_by else None
