from typing import Optional

from sqlalchemy.orm import Session

from app.core.enums import DraftStatus, Role
from app.core.exceptions import ConflictError, NotFoundError
from app.core.time import utcnow
from app.models.draft import ContentDraft
from app.models.user import User
from app.repositories.draft_repository import DraftRepository
from app.schemas.draft import DraftUpdate

CREATOR_ROLES = {Role.OWNER.value, Role.MARKETER.value}


def _org(user: User) -> int:
    if user.organization_id is None:  # platform admins have none and never reach content routes
        raise NotFoundError("Content not found")
    return user.organization_id


EDITABLE_STATUSES = {DraftStatus.DRAFT.value, DraftStatus.REVISION_REQUESTED.value}


class DraftService:
    """Draft access rules and the marketer's side of the workflow.

    Visibility (always inside the user's own organization):
      * Owner / Marketer: only drafts they created.
      * Reviewer: every draft of the organization that has been submitted (anything except DRAFT).
    Anything else, including every draft of another organization, looks like "not found"
    so record ids cannot be probed."""

    def __init__(self, db: Session):
        self.db = db
        self.drafts = DraftRepository(db)

    # ---- reading -----------------------------------------------------------

    def get_visible(self, user: User, draft_id: int, for_update: bool = False) -> ContentDraft:
        draft = self.drafts.get(draft_id, _org(user), for_update=for_update)
        if draft is None or not self._can_view(user, draft):
            raise NotFoundError("Content not found")
        return draft

    def list(
        self,
        user: User,
        *,
        search: Optional[str],
        content_type: Optional[str],
        status: Optional[str],
        page: int,
        page_size: int,
    ) -> tuple[list[ContentDraft], int]:
        is_reviewer = user.role == Role.REVIEWER.value
        return self.drafts.search(
            organization_id=_org(user),
            creator_id=None if is_reviewer else user.id,
            hide_drafts=is_reviewer,
            search=search,
            content_type=content_type,
            status=status,
            limit=page_size,
            offset=(page - 1) * page_size,
        )

    # ---- marketer actions --------------------------------------------------

    def update(self, user: User, draft_id: int, data: DraftUpdate) -> ContentDraft:
        draft = self._get_owned(user, draft_id, for_update=True)
        if draft.status not in EDITABLE_STATUSES:
            raise ConflictError(
                f"Content with status {draft.status} cannot be edited. "
                "Only drafts and drafts with requested revisions can be changed."
            )
        if data.title is not None:
            draft.title = data.title
        if data.final_content is not None:
            draft.final_content = data.final_content  # generated_content is never touched
        self.db.commit()
        return draft

    def submit_for_review(self, user: User, draft_id: int) -> ContentDraft:
        draft = self._get_owned(user, draft_id, for_update=True)
        if draft.status not in EDITABLE_STATUSES:
            raise ConflictError(f"Content with status {draft.status} cannot be submitted for review")
        if not draft.final_content.strip():
            raise ConflictError("Empty content cannot be submitted for review")
        draft.status = DraftStatus.IN_REVIEW.value
        draft.submitted_at = utcnow()
        self.db.commit()
        return draft

    # ---- helpers -----------------------------------------------------------

    def _get_owned(self, user: User, draft_id: int, for_update: bool = False) -> ContentDraft:
        draft = self.drafts.get(draft_id, _org(user), for_update=for_update)
        if draft is None or draft.creator_id != user.id or user.role not in CREATOR_ROLES:
            raise NotFoundError("Content not found")
        return draft

    @staticmethod
    def _can_view(user: User, draft: ContentDraft) -> bool:
        if user.role == Role.REVIEWER.value:
            return draft.status != DraftStatus.DRAFT.value
        return draft.creator_id == user.id
