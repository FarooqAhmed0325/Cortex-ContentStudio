from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.core.enums import ContentType


class TemplateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    content_type: ContentType
    version: int
    is_active: bool
    template_body: str
    created_at: datetime
