from pydantic import BaseModel

from app.core.enums import Role
from app.schemas.calendar import CalendarEventOut
from app.schemas.draft import DraftSummary


class DashboardOut(BaseModel):
    role: Role
    # Marketer keys: total_content, drafts, in_review, revision_requested,
    #   approved, scheduled, brands
    # Reviewer keys: pending_reviews, reviewed_by_me, approved_by_me, revisions_requested_by_me
    stats: dict[str, int]
    recent_content: list[DraftSummary] = []
    upcoming_schedules: list[CalendarEventOut] = []
    pending_reviews: list[DraftSummary] = []
