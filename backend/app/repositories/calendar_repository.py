from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.calendar import CalendarEvent
from app.core.enums import CalendarStatus


class CalendarRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, event: CalendarEvent) -> CalendarEvent:
        self.db.add(event)
        self.db.flush()
        return event

    def get(self, event_id: int, organization_id: int) -> Optional[CalendarEvent]:
        stmt = select(CalendarEvent).where(
            CalendarEvent.id == event_id, CalendarEvent.organization_id == organization_id
        )
        return self.db.scalars(stmt).unique().first()

    def get_active_for_draft(self, draft_id: int) -> Optional[CalendarEvent]:
        stmt = select(CalendarEvent).where(
            CalendarEvent.draft_id == draft_id,
            CalendarEvent.status == CalendarStatus.SCHEDULED.value,
        )
        return self.db.scalars(stmt).unique().first()

    def list_between(self, organization_id: int, user_id: int, start: datetime, end: datetime) -> list[CalendarEvent]:
        stmt = (
            select(CalendarEvent)
            .where(
                CalendarEvent.organization_id == organization_id,
                CalendarEvent.created_by == user_id,
                CalendarEvent.status == CalendarStatus.SCHEDULED.value,
                CalendarEvent.scheduled_at >= start,
                CalendarEvent.scheduled_at < end,
            )
            .order_by(CalendarEvent.scheduled_at.asc(), CalendarEvent.id.asc())
        )
        return list(self.db.scalars(stmt).unique())

    def upcoming(self, organization_id: int, user_id: int, now: datetime, limit: int = 5) -> list[CalendarEvent]:
        stmt = (
            select(CalendarEvent)
            .where(
                CalendarEvent.organization_id == organization_id,
                CalendarEvent.created_by == user_id,
                CalendarEvent.status == CalendarStatus.SCHEDULED.value,
                CalendarEvent.scheduled_at >= now,
            )
            .order_by(CalendarEvent.scheduled_at.asc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).unique())
