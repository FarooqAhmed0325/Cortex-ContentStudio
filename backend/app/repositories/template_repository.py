from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.template import PromptTemplate


class TemplateRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_active(self) -> list[PromptTemplate]:
        stmt = (
            select(PromptTemplate)
            .where(PromptTemplate.is_active.is_(True))
            .order_by(PromptTemplate.content_type)
        )
        return list(self.db.scalars(stmt))

    def get_active(self, content_type: str) -> Optional[PromptTemplate]:
        stmt = select(PromptTemplate).where(
            PromptTemplate.content_type == content_type, PromptTemplate.is_active.is_(True)
        )
        return self.db.scalar(stmt)

    def publish_version(self, content_type: str, name: str, body: str) -> PromptTemplate:
        """Make `body` the active template for `content_type`.

        A new version row is created and older versions are deactivated, so
        drafts keep pointing at the exact template that produced them."""
        latest = self.db.scalar(
            select(func.max(PromptTemplate.version)).where(PromptTemplate.content_type == content_type)
        )
        for old in self.db.scalars(
            select(PromptTemplate).where(
                PromptTemplate.content_type == content_type, PromptTemplate.is_active.is_(True)
            )
        ):
            old.is_active = False
        template = PromptTemplate(
            name=name,
            content_type=content_type,
            template_body=body,
            version=(latest or 0) + 1,
            is_active=True,
        )
        self.db.add(template)
        self.db.flush()
        return template
