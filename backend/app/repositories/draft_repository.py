from typing import Optional

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.draft import ContentDraft
from app.core.enums import DraftStatus


def _like_pattern(term: str) -> str:
    """Escape LIKE wildcards so user input is matched literally."""
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


class DraftRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, draft: ContentDraft) -> ContentDraft:
        self.db.add(draft)
        self.db.flush()
        return draft

    def get(self, draft_id: int, organization_id: int, for_update: bool = False) -> Optional[ContentDraft]:
        # The organization is part of the lookup: another organization's draft is simply not found.
        stmt = select(ContentDraft).where(
            ContentDraft.id == draft_id, ContentDraft.organization_id == organization_id
        )
        if for_update:
            # Lock only the draft row; the joined users/brands rows stay unlocked.
            stmt = stmt.with_for_update(of=ContentDraft)
        return self.db.scalars(stmt).unique().first()

    def search(
        self,
        *,
        organization_id: int,
        creator_id: Optional[int] = None,
        hide_drafts: bool = False,
        search: Optional[str] = None,
        content_type: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[ContentDraft], int]:
        conditions = [ContentDraft.organization_id == organization_id]
        if creator_id is not None:
            conditions.append(ContentDraft.creator_id == creator_id)
        if hide_drafts:
            conditions.append(ContentDraft.status != DraftStatus.DRAFT.value)
        if content_type:
            conditions.append(ContentDraft.content_type == content_type)
        if status:
            conditions.append(ContentDraft.status == status)
        if search:
            pattern = _like_pattern(search)
            conditions.append(
                or_(
                    ContentDraft.title.ilike(pattern, escape="\\"),
                    ContentDraft.topic.ilike(pattern, escape="\\"),
                    ContentDraft.final_content.ilike(pattern, escape="\\"),
                )
            )
        total = self.db.scalar(select(func.count()).select_from(ContentDraft).where(*conditions)) or 0
        stmt = (
            select(ContentDraft)
            .where(*conditions)
            .order_by(ContentDraft.created_at.desc(), ContentDraft.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt).unique()), total

    def pending_review(self, organization_id: int, limit: int, offset: int = 0) -> tuple[list[ContentDraft], int]:
        conditions = (
            ContentDraft.organization_id == organization_id,
            ContentDraft.status == DraftStatus.IN_REVIEW.value,
        )
        total = self.db.scalar(select(func.count()).select_from(ContentDraft).where(*conditions)) or 0
        stmt = (
            select(ContentDraft)
            .where(*conditions)
            .order_by(ContentDraft.submitted_at.asc(), ContentDraft.id.asc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt).unique()), total

    def count_by_status(self, organization_id: int, creator_id: Optional[int] = None) -> dict[str, int]:
        stmt = (
            select(ContentDraft.status, func.count())
            .where(ContentDraft.organization_id == organization_id)
            .group_by(ContentDraft.status)
        )
        if creator_id is not None:
            stmt = stmt.where(ContentDraft.creator_id == creator_id)
        return {status: count for status, count in self.db.execute(stmt)}

    def recent(self, organization_id: int, creator_id: int, limit: int = 5) -> list[ContentDraft]:
        stmt = (
            select(ContentDraft)
            .where(ContentDraft.organization_id == organization_id, ContentDraft.creator_id == creator_id)
            .order_by(ContentDraft.created_at.desc(), ContentDraft.id.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).unique())
