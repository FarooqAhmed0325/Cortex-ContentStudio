from datetime import datetime
from typing import Annotated, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.core.enums import Role
from app.core.security import password_problem

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
OrgName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=160)]
Industry = Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)]


def check_password(value: str) -> str:
    problem = password_problem(value)
    if problem:
        raise ValueError(problem)
    return value


class RegisterRequest(BaseModel):
    """Self-service organization registration. The caller becomes the organization's owner.

    There is deliberately NO role field and unknown fields are rejected, so nobody can ask to be
    a platform admin, marketer or reviewer through this public endpoint."""

    model_config = ConfigDict(extra="forbid")

    name: Name
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    organization_name: OrgName
    organization_industry: Industry = ""

    _password_rules = field_validator("password")(check_password)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: Role
    organization_id: Optional[int] = None
    organization_name: Optional[str] = None
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut

class ChangePasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=8, max_length=72)
    confirm_password: str = Field(min_length=1, max_length=72)

    _password_rules = field_validator("new_password")(check_password)

    @model_validator(mode="after")
    def passwords_match(self):
        if self.new_password != self.confirm_password:
            raise ValueError("New password and confirmation do not match")
        return self