from datetime import datetime

from fastapi import APIRouter, Response, status

from app.core.dependencies import ContentCreator, DbSession
from app.schemas.calendar import CalendarEventOut, ScheduleCreate, ScheduleUpdate
from app.services.calendar_service import CalendarService

router = APIRouter(prefix="/calendar", tags=["calendar"])


@router.post("", response_model=CalendarEventOut, status_code=status.HTTP_201_CREATED)
def schedule_content(payload: ScheduleCreate, user: ContentCreator, db: DbSession) -> CalendarEventOut:
    event = CalendarService(db).schedule(user, payload.draft_id, payload.scheduled_at)
    return CalendarEventOut.model_validate(event)


@router.get("", response_model=list[CalendarEventOut])
def list_events(start: datetime, end: datetime, user: ContentCreator, db: DbSession) -> list[CalendarEventOut]:
    """Scheduled items with start <= scheduled_at < end (ISO 8601 timestamps)."""
    return [CalendarEventOut.model_validate(e) for e in CalendarService(db).list_between(user, start, end)]


@router.patch("/{event_id}", response_model=CalendarEventOut)
def reschedule(event_id: int, payload: ScheduleUpdate, user: ContentCreator, db: DbSession) -> CalendarEventOut:
    event = CalendarService(db).reschedule(user, event_id, payload.scheduled_at)
    return CalendarEventOut.model_validate(event)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def cancel(event_id: int, user: ContentCreator, db: DbSession) -> Response:
    CalendarService(db).cancel(user, event_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
