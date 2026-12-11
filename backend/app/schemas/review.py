from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

from app.core.enums import ReviewDecision
from app.schemas.draft import DraftOut


class ReviewCreate(BaseModel):
    decision: ReviewDecision
    feedback: Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)] = ""

    @model_validator(mode="after")
    def _feedback_required_for_revision(self) -> "ReviewCreate":
        if self.decision == ReviewDecision.REVISION_REQUESTED and not self.feedback:
            raise ValueError("Feedback is required when requesting a revision")
        return self


class ReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    draft_id: int
    reviewer_id: int
    reviewer_name: str
    decision: ReviewDecision
    feedback: str
    reviewed_at: datetime


class ReviewResult(BaseModel):
    draft: DraftOut
    review: ReviewOut
