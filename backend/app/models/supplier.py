from sqlalchemy import CheckConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.enums import SupplierStatus
from app.models.mixins import TimestampMixin


class Supplier(TimestampMixin, Base):
    __tablename__ = "suppliers"
    __table_args__ = (
        CheckConstraint(
            "quality_rating IS NULL OR quality_rating BETWEEN 0 AND 100",
            name="ck_suppliers_quality_rating_range",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    supplier_code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    company_name: Mapped[str | None] = mapped_column(String(200))
    contact_person: Mapped[str | None] = mapped_column(String(120))
    email: Mapped[str | None] = mapped_column(String(255))
    phone: Mapped[str | None] = mapped_column(String(40))
    address: Mapped[str | None] = mapped_column(String(255))
    city: Mapped[str | None] = mapped_column(String(100))
    state: Mapped[str | None] = mapped_column(String(100))
    country: Mapped[str | None] = mapped_column(String(100))
    # 0-100 supplier quality score; NULL until the supplier has been rated.
    quality_rating: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(
        String(20), default=SupplierStatus.ACTIVE.value, index=True
    )

    issues: Mapped[list["QualityIssue"]] = relationship(back_populates="supplier")  # noqa: F821

    @property
    def location(self) -> str:
        """Human-readable "City, State" used by list screens."""
        return ", ".join(part for part in (self.city, self.state) if part)
