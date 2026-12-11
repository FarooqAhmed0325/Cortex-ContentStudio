from datetime import datetime

from pydantic import AwareDatetime, BaseModel, ConfigDict

from app.core.enums import CalendarStatus, ContentType, DraftStatus


class ScheduleCreate(BaseModel):
    draft_id: int
    # AwareDatetime rejects values without a timezone, so the time is never ambiguous.
    scheduled_at: AwareDatetime


class ScheduleUpdate(BaseModel):
    scheduled_at: AwareDatetime


class CalendarEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    draft_id: int
    scheduled_at: datetime
    status: CalendarStatus
    draft_title: str
    content_type: ContentType
    brand_name: str
    draft_status: DraftStatus
    created_at: datetime
    updated_at: datetime
