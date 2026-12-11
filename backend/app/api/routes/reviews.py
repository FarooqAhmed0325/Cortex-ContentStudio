from typing import Annotated

from fastapi import APIRouter, Query

from app.core.dependencies import DbSession, OrgMember, ReviewerUser
from app.schemas.draft import DraftListOut, DraftOut, DraftSummary
from app.schemas.review import ReviewCreate, ReviewOut, ReviewResult
from app.services.review_service import ReviewService

router = APIRouter(tags=["reviews"])


@router.get("/reviews/pending", response_model=DraftListOut)
def pending_reviews(
    reviewer: ReviewerUser,
    db: DbSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> DraftListOut:
    items, total = ReviewService(db).pending_queue(reviewer, page, page_size)
    return DraftListOut(
        items=[DraftSummary.model_validate(d) for d in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/content/{draft_id}/reviews", response_model=list[ReviewOut])
def review_history(draft_id: int, user: OrgMember, db: DbSession) -> list[ReviewOut]:
    return [ReviewOut.model_validate(r) for r in ReviewService(db).history(user, draft_id)]


@router.post("/content/{draft_id}/review", response_model=ReviewResult)
def submit_review(draft_id: int, payload: ReviewCreate, reviewer: ReviewerUser, db: DbSession) -> ReviewResult:
    draft, record = ReviewService(db).review(reviewer, draft_id, payload)
    return ReviewResult(draft=DraftOut.model_validate(draft), review=ReviewOut.model_validate(record))
