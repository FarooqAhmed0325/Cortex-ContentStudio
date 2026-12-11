from datetime import datetime
from typing import Annotated, Optional

from pydantic import BaseModel, ConfigDict, StringConstraints

Short = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
Medium = Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]
Long = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
RequiredName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
RequiredShort = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class BrandCreate(BaseModel):
    brand_name: RequiredName
    industry: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] = ""
    description: Long = ""
    brand_voice: RequiredShort
    personality: Short = ""
    target_audience: Medium = ""
    writing_style: Long = ""
    preferred_words: Long = ""
    avoided_words: Long = ""


class BrandUpdate(BaseModel):
    """All fields optional: only the fields that are sent are changed."""

    brand_name: Optional[RequiredName] = None
    industry: Optional[Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)]] = None
    description: Optional[Long] = None
    brand_voice: Optional[RequiredShort] = None
    personality: Optional[Short] = None
    target_audience: Optional[Medium] = None
    writing_style: Optional[Long] = None
    preferred_words: Optional[Long] = None
    avoided_words: Optional[Long] = None


class BrandOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    brand_name: str
    industry: str
    description: str
    brand_voice: str
    personality: str
    target_audience: str
    writing_style: str
    preferred_words: str
    avoided_words: str
    created_at: datetime
    updated_at: datetime
