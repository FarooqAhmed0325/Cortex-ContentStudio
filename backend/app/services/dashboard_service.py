from sqlalchemy.orm import Session

from app.core.enums import DraftStatus, ReviewDecision, Role
from app.core.time import utcnow
from app.models.user import User
from app.repositories.brand_repository import BrandRepository
from app.repositories.calendar_repository import CalendarRepository
from app.repositories.draft_repository import DraftRepository
from app.repositories.review_repository import ReviewRepository
from app.schemas.calendar import CalendarEventOut
from app.schemas.dashboard import DashboardOut
from app.schemas.draft import DraftSummary


class DashboardService:
    """Every number comes from a database query; nothing is hardcoded."""

    def __init__(self, db: Session):
        self.drafts = DraftRepository(db)
        self.brands = BrandRepository(db)
        self.calendar = CalendarRepository(db)
        self.reviews = ReviewRepository(db)

    @staticmethod
    def _org(user: User) -> int:
        assert user.organization_id is not None  # only organization roles reach the dashboard
        return user.organization_id

    def build(self, user: User) -> DashboardOut:
        if user.role == Role.REVIEWER.value:
            return self._reviewer_dashboard(user)
        return self._marketer_dashboard(user)

    def _marketer_dashboard(self, user: User) -> DashboardOut:
        org_id = self._org(user)
        counts = self.drafts.count_by_status(org_id, creator_id=user.id)
        stats = {
            "total_content": sum(counts.values()),
            "drafts": counts.get(DraftStatus.DRAFT.value, 0),
            "in_review": counts.get(DraftStatus.IN_REVIEW.value, 0),
            "revision_requested": counts.get(DraftStatus.REVISION_REQUESTED.value, 0),
            "approved": counts.get(DraftStatus.APPROVED.value, 0),
            "scheduled": counts.get(DraftStatus.SCHEDULED.value, 0),
            "brands": self.brands.count_for_org(org_id),
        }
        return DashboardOut(
            role=Role(user.role),  # owner or marketer
            stats=stats,
            recent_content=[DraftSummary.model_validate(d) for d in self.drafts.recent(org_id, user.id, 5)],
            upcoming_schedules=[
                CalendarEventOut.model_validate(e) for e in self.calendar.upcoming(org_id, user.id, utcnow(), 5)
            ],
        )

    def _reviewer_dashboard(self, user: User) -> DashboardOut:
        org_id = self._org(user)
        counts = self.drafts.count_by_status(org_id)
        mine = self.reviews.count_by_decision(user.id)
        pending, _ = self.drafts.pending_review(org_id, limit=5)
        stats = {
            "pending_reviews": counts.get(DraftStatus.IN_REVIEW.value, 0),
            "reviewed_by_me": sum(mine.values()),
            "approved_by_me": mine.get(ReviewDecision.APPROVED.value, 0),
            "revisions_requested_by_me": mine.get(ReviewDecision.REVISION_REQUESTED.value, 0),
        }
        return DashboardOut(
            role=Role.REVIEWER,
            stats=stats,
            pending_reviews=[DraftSummary.model_validate(d) for d in pending],
        )
