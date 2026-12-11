from datetime import datetime
from typing import Annotated, Any, Optional

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

from app.core.enums import ContentType, DraftStatus, Tone


class DraftSummary(BaseModel):
    """Compact view used in lists."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content_type: ContentType
    tone: Tone
    status: DraftStatus
    brand_id: int
    brand_name: str
    creator_id: int
    creator_name: str
    excerpt: str
    created_at: datetime
    updated_at: datetime
    submitted_at: Optional[datetime] = None


class DraftOut(DraftSummary):
    """Full view, including the untouched AI output and the edited version."""

    topic: str
    template_id: Optional[int] = None
    generation_options: dict[str, Any]
    generated_content: str
    final_content: str


class DraftUpdate(BaseModel):
    title: Optional[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]] = None
    final_content: Optional[
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60000)]
    ] = None

    @model_validator(mode="after")
    def _at_least_one_field(self) -> "DraftUpdate":
        if self.title is None and self.final_content is None:
            raise ValueError("Provide title and/or final_content")
        return self


class DraftListOut(BaseModel):
    items: list[DraftSummary]
    total: int
    page: int
    page_size: int
