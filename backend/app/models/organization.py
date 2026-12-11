from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import OrganizationStatus, sql_in
from app.core.time import utcnow
from app.database.base import Base


class Organization(Base):
    """A tenant (one company). Everything a company owns carries its organization_id."""

    __tablename__ = "organizations"
    __table_args__ = (
        CheckConstraint(f"status IN ({sql_in(OrganizationStatus)})", name="ck_organizations_status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), index=True)
    industry: Mapped[str] = mapped_column(String(120), default="")
    status: Mapped[str] = mapped_column(String(20), default=OrganizationStatus.ACTIVE.value, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, server_default=func.now()
    )
