from enum import Enum
from typing import Annotated, Optional

from pydantic import BaseModel, Field, StringConstraints, field_validator, model_validator

from app.core.enums import ContentType, Tone

DEFAULT_BLOG_WORD_COUNT = 800


class HashtagPreference(str, Enum):
    NONE = "none"
    FEW = "few"
    MANY = "many"


def _opt(max_length: int):
    """Optional text field: whitespace is trimmed and the length is capped."""
    return Optional[Annotated[str, StringConstraints(strip_whitespace=True, max_length=max_length)]]


class GenerateRequest(BaseModel):
    brand_id: int
    content_type: ContentType
    tone: Tone
    # Blog topic, advertisement product/service, or caption subject.
    topic: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]

    product_description: _opt(2000) = None
    audience: _opt(300) = None
    additional_instructions: _opt(2000) = None

    # Blog
    word_count: Optional[int] = Field(default=None, ge=100, le=3000)
    keywords: _opt(300) = None

    # Advertisement
    objective: _opt(200) = None

    # Advertisement and caption
    platform: _opt(100) = None
    call_to_action: _opt(200) = None

    # Caption
    hashtag_preference: Optional[HashtagPreference] = None

    @field_validator(
        "product_description",
        "audience",
        "additional_instructions",
        "keywords",
        "objective",
        "platform",
        "call_to_action",
        mode="after",
    )
    @classmethod
    def _blank_to_none(cls, value: Optional[str]) -> Optional[str]:
        return value or None

    @model_validator(mode="after")
    def _apply_content_type_defaults(self) -> "GenerateRequest":
        if self.content_type == ContentType.BLOG and self.word_count is None:
            self.word_count = DEFAULT_BLOG_WORD_COUNT
        if self.content_type == ContentType.CAPTION and self.hashtag_preference is None:
            self.hashtag_preference = HashtagPreference.FEW
        return self
