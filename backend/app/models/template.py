from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import utcnow
from app.database.base import Base
from app.core.enums import ContentType, sql_in


class PromptTemplate(Base):
    """A versioned prompt template. Only one version per content type is active."""

    __tablename__ = "prompt_templates"
    __table_args__ = (
        CheckConstraint(f"content_type IN ({sql_in(ContentType)})", name="ck_prompt_templates_content_type"),
        UniqueConstraint("content_type", "version", name="uq_prompt_template_type_version"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    content_type: Mapped[str] = mapped_column(String(20), index=True)
    template_body: Mapped[str] = mapped_column(Text)
    version: Mapped[int] = mapped_column(Integer, default=1)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now()
    )
