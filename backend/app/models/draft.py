import re
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import JSON, CheckConstraint, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.time import utcnow
from app.database.base import Base
from app.models.brand import BrandProfile
from app.core.enums import ContentType, DraftStatus, Tone, sql_in
from app.models.user import User


class ContentDraft(Base):
    __tablename__ = "content_drafts"
    __table_args__ = (
        CheckConstraint(f"content_type IN ({sql_in(ContentType)})", name="ck_content_drafts_content_type"),
        CheckConstraint(f"tone IN ({sql_in(Tone)})", name="ck_content_drafts_tone"),
        CheckConstraint(f"status IN ({sql_in(DraftStatus)})", name="ck_content_drafts_status"),
        Index("ix_content_drafts_creator_status", "creator_id", "status"),
        Index("ix_content_drafts_org_status", "organization_id", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="RESTRICT"), index=False
    )
    creator_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    # RESTRICT: a brand that has content cannot be deleted (usage rule).
    brand_id: Mapped[int] = mapped_column(ForeignKey("brand_profiles.id", ondelete="RESTRICT"), index=True)
    template_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("prompt_templates.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(200))
    content_type: Mapped[str] = mapped_column(String(20), index=True)
    tone: Mapped[str] = mapped_column(String(20))
    topic: Mapped[str] = mapped_column(Text)
    generation_options: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    # Original AI output: never modified after creation.
    generated_content: Mapped[str] = mapped_column(Text)
    # Working copy that the marketer edits.
    final_content: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default=DraftStatus.DRAFT.value, index=True)
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now(), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, server_default=func.now()
    )

    # Many-to-one relationships are loaded together with the draft (one query).
    creator: Mapped[User] = relationship(lazy="joined")
    brand: Mapped[BrandProfile] = relationship(lazy="joined")

    @property
    def brand_name(self) -> str:
        return self.brand.brand_name if self.brand else ""

    @property
    def creator_name(self) -> str:
        return self.creator.name if self.creator else ""

    @property
    def excerpt(self) -> str:
        text = re.sub(r"[#*_>`\-]+", " ", self.final_content or "")
        return " ".join(text.split())[:180]
