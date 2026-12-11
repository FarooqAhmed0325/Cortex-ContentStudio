from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utcnow
from app.database.base import Base
from app.models.draft import ContentDraft
from app.core.enums import CalendarStatus, sql_in


class CalendarEvent(Base):
    """Internal schedule entry. Cancelled events are kept for history."""

    __tablename__ = "calendar_events"
    __table_args__ = (
        CheckConstraint(f"status IN ({sql_in(CalendarStatus)})", name="ck_calendar_events_status"),
        # A draft can have at most one active schedule.
        Index(
            "uq_calendar_one_active_per_draft",
            "draft_id",
            unique=True,
            postgresql_where=text("status = 'SCHEDULED'"),
            sqlite_where=text("status = 'SCHEDULED'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="RESTRICT"), index=True
    )
    draft_id: Mapped[int] = mapped_column(ForeignKey("content_drafts.id", ondelete="CASCADE"), index=True)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    status: Mapped[str] = mapped_column(String(20), default=CalendarStatus.SCHEDULED.value)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, server_default=func.now()
    )

    draft: Mapped[ContentDraft] = relationship(lazy="joined")

    @property
    def draft_title(self) -> str:
        return self.draft.title

    @property
    def content_type(self) -> str:
        return self.draft.content_type

    @property
    def brand_name(self) -> str:
        return self.draft.brand_name

    @property
    def draft_status(self) -> str:
        return self.draft.status
