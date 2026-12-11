from typing import Annotated, Optional

from fastapi import APIRouter, Query

from app.core.dependencies import OrgMember, DbSession, ContentCreator
from app.core.enums import ContentType, DraftStatus
from app.schemas.draft import DraftListOut, DraftOut, DraftSummary, DraftUpdate
from app.services.draft_service import DraftService

router = APIRouter(prefix="/content", tags=["content"])


@router.get("", response_model=DraftListOut)
def list_content(
    user: OrgMember,
    db: DbSession,
    search: Annotated[Optional[str], Query(max_length=100)] = None,
    content_type: Optional[ContentType] = None,
    status: Optional[DraftStatus] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> DraftListOut:
    items, total = DraftService(db).list(
        user,
        search=search.strip() if search else None,
        content_type=content_type.value if content_type else None,
        status=status.value if status else None,
        page=page,
        page_size=page_size,
    )
    return DraftListOut(
        items=[DraftSummary.model_validate(d) for d in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{draft_id}", response_model=DraftOut)
def get_content(draft_id: int, user: OrgMember, db: DbSession) -> DraftOut:
    return DraftOut.model_validate(DraftService(db).get_visible(user, draft_id))


@router.patch("/{draft_id}", response_model=DraftOut)
def update_content(draft_id: int, payload: DraftUpdate, user: ContentCreator, db: DbSession) -> DraftOut:
    return DraftOut.model_validate(DraftService(db).update(user, draft_id, payload))


@router.post("/{draft_id}/submit-review", response_model=DraftOut)
def submit_for_review(draft_id: int, user: ContentCreator, db: DbSession) -> DraftOut:
    return DraftOut.model_validate(DraftService(db).submit_for_review(user, draft_id))
