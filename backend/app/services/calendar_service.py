from datetime import datetime, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.enums import CalendarStatus, DraftStatus
from app.core.exceptions import ConflictError, NotFoundError, ValidationAppError
from app.core.time import ensure_utc, utcnow
from app.models.calendar import CalendarEvent
from app.models.user import User
from app.repositories.calendar_repository import CalendarRepository
from app.repositories.draft_repository import DraftRepository

MAX_RANGE = timedelta(days=93)


def _org(user: User) -> int:
    if user.organization_id is None:  # platform admins have none and never reach calendar routes
        raise NotFoundError("Scheduled entry not found")
    return user.organization_id


class CalendarService:
    """Internal scheduling only. Nothing is published to external networks."""

    def __init__(self, db: Session):
        self.db = db
        self.events = CalendarRepository(db)
        self.drafts = DraftRepository(db)

    def schedule(self, user: User, draft_id: int, scheduled_at: datetime) -> CalendarEvent:
        self._require_future(scheduled_at)
        draft = self.drafts.get(draft_id, _org(user), for_update=True)
        if draft is None or draft.creator_id != user.id:
            raise NotFoundError("Content not found")
        if draft.status == DraftStatus.SCHEDULED.value:
            raise ConflictError("This content is already scheduled. Reschedule the existing entry instead.")
        if draft.status != DraftStatus.APPROVED.value:
            raise ConflictError("Only approved content can be scheduled")

        event = CalendarEvent(
            organization_id=draft.organization_id,
            draft_id=draft.id,
            created_by=user.id,
            scheduled_at=ensure_utc(scheduled_at),
            status=CalendarStatus.SCHEDULED.value,
        )
        draft.status = DraftStatus.SCHEDULED.value
        try:
            self.events.add(event)
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ConflictError("This content is already scheduled") from None
        return event

    def list_between(self, user: User, start: datetime, end: datetime) -> list[CalendarEvent]:
        start, end = ensure_utc(start), ensure_utc(end)
        if end <= start:
            raise ValidationAppError("'end' must be after 'start'")
        if end - start > MAX_RANGE:
            raise ValidationAppError("The requested date range is too large (maximum 93 days)")
        return self.events.list_between(_org(user), user.id, start, end)

    def reschedule(self, user: User, event_id: int, scheduled_at: datetime) -> CalendarEvent:
        self._require_future(scheduled_at)
        event = self._get_active_owned(user, event_id)
        event.scheduled_at = ensure_utc(scheduled_at)
        self.db.commit()
        return event

    def cancel(self, user: User, event_id: int) -> None:
        event = self._get_active_owned(user, event_id)
        draft = self.drafts.get(event.draft_id, event.organization_id, for_update=True)
        event.status = CalendarStatus.CANCELLED.value
        if draft is not None and draft.status == DraftStatus.SCHEDULED.value:
            draft.status = DraftStatus.APPROVED.value  # back to approved, eligible to schedule again
        self.db.commit()

    # ---- helpers -----------------------------------------------------------

    def _get_active_owned(self, user: User, event_id: int) -> CalendarEvent:
        event = self.events.get(event_id, _org(user))
        if (
            event is None
            or event.created_by != user.id
            or event.status != CalendarStatus.SCHEDULED.value
        ):
            raise NotFoundError("Scheduled entry not found")
        return event

    @staticmethod
    def _require_future(value: datetime) -> None:
        if ensure_utc(value) <= utcnow():
            raise ValidationAppError("The scheduled time must be in the future")
