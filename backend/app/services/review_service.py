from sqlalchemy.orm import Session

from app.core.enums import DraftStatus, ReviewDecision
from app.core.exceptions import ConflictError
from app.models.draft import ContentDraft
from app.models.review import ReviewRecord
from app.models.user import User
from app.repositories.draft_repository import DraftRepository
from app.repositories.review_repository import ReviewRepository
from app.schemas.review import ReviewCreate
from app.services.draft_service import DraftService


class ReviewService:
    def __init__(self, db: Session):
        self.db = db
        self.drafts = DraftRepository(db)
        self.reviews = ReviewRepository(db)
        self.draft_service = DraftService(db)

    def pending_queue(self, user: User, page: int, page_size: int) -> tuple[list[ContentDraft], int]:
        assert user.organization_id is not None
        return self.drafts.pending_review(user.organization_id, limit=page_size, offset=(page - 1) * page_size)

    def history(self, user: User, draft_id: int) -> list[ReviewRecord]:
        # Reuses the draft visibility rules (owner marketer, or any reviewer for submitted drafts).
        draft = self.draft_service.get_visible(user, draft_id)
        return self.reviews.list_for_draft(draft.id, draft.organization_id)

    def review(
        self, reviewer: User, draft_id: int, data: ReviewCreate
    ) -> tuple[ContentDraft, ReviewRecord]:
        # Lock the row so two reviewers cannot decide on the same submission at once.
        draft = self.draft_service.get_visible(reviewer, draft_id, for_update=True)
        if draft.status != DraftStatus.IN_REVIEW.value:
            raise ConflictError(f"Only content that is in review can be reviewed (current status: {draft.status})")

        record = ReviewRecord(
            organization_id=draft.organization_id,
            draft_id=draft.id,
            reviewer_id=reviewer.id,
            decision=data.decision.value,
            feedback=data.feedback,
        )
        self.reviews.add(record)
        draft.status = (
            DraftStatus.APPROVED.value
            if data.decision == ReviewDecision.APPROVED
            else DraftStatus.REVISION_REQUESTED.value
        )
        self.db.commit()
        return draft, record
