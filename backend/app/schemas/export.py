from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.core.enums import ExportFormat


class ExportCreate(BaseModel):
    draft_id: int
    file_format: ExportFormat


class ExportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    draft_id: int
    file_format: ExportFormat
    file_name: str
    exported_at: datetime
