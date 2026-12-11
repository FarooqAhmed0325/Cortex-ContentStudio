from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Text, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utcnow
from app.database.base import Base
from app.core.enums import ReviewDecision, sql_in
from app.models.user import User


class ReviewRecord(Base):
    """One reviewer decision. A draft keeps its full review history."""

    __tablename__ = "review_records"
    __table_args__ = (
        CheckConstraint(f"decision IN ({sql_in(ReviewDecision)})", name="ck_review_records_decision"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="RESTRICT"), index=True
    )
    draft_id: Mapped[int] = mapped_column(ForeignKey("content_drafts.id", ondelete="CASCADE"), index=True)
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    decision: Mapped[str] = mapped_column(String(30))
    feedback: Mapped[str] = mapped_column(Text, default="")
    reviewed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now()
    )

    reviewer: Mapped[User] = relationship(lazy="joined")

    @property
    def reviewer_name(self) -> str:
        return self.reviewer.name if self.reviewer else ""
