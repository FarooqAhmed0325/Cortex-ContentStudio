"""Schemas for invitations, team management and the platform admin area."""

from datetime import datetime
from typing import Annotated, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.enums import INVITABLE_ROLES, InvitationStatus, OrganizationStatus, Role
from app.schemas.auth import Name, TokenResponse, check_password

__all__ = ["TokenResponse"]


class OrganizationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    industry: str
    status: OrganizationStatus
    created_at: datetime


class MemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: Role
    is_active: bool
    created_at: datetime


# ---- invitations ---------------------------------------------------------


class InvitationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    role: Role

    @field_validator("role")
    @classmethod
    def _only_invitable(cls, value: Role) -> Role:
        if value not in INVITABLE_ROLES:
            raise ValueError("Invitations can only be for the roles 'marketer' or 'reviewer'")
        return value


class InvitationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    role: Role
    status: InvitationStatus
    expires_at: datetime
    created_at: datetime
    accepted_at: Optional[datetime] = None


class InvitationCreated(BaseModel):
    """Returned to the owner right after inviting. The link is shown here (and only here) so the
    owner can share it manually when email is not configured."""

    invitation: InvitationOut
    invite_link: str
    email_sent: bool
    email_error: Optional[str] = None


class InvitationLookup(BaseModel):
    """What the invited person sees before accepting. Contains no secrets."""

    organization_name: str
    email: str
    role: Role
    expires_at: datetime


class InvitationLookupRequest(BaseModel):
    token: Annotated[str, Field(min_length=20, max_length=200)]


class InvitationAccept(BaseModel):
    """Only the token, a display name and a password. Role and organization come from the
    invitation itself; extra fields are rejected."""

    model_config = ConfigDict(extra="forbid")

    token: Annotated[str, Field(min_length=20, max_length=200)]
    name: Name
    password: str = Field(min_length=8, max_length=72)

    _password_rules = field_validator("password")(check_password)


# ---- team (owner) --------------------------------------------------------


class TeamStats(BaseModel):
    members: int
    owners: int
    marketers: int
    reviewers: int
    pending_invitations: int
    brands: int
    content_items: int


class TeamOut(BaseModel):
    organization: OrganizationOut
    members: list[MemberOut]
    invitations: list[InvitationOut]
    stats: TeamStats


# ---- platform admin ------------------------------------------------------


class AdminStats(BaseModel):
    organizations_total: int
    organizations_by_status: dict[str, int]
    users_total: int
    owners: int
    marketers: int
    reviewers: int
    content_total: int
    pending_invitations: int


class AdminOrganizationSummary(OrganizationOut):
    owner_name: Optional[str] = None
    owner_email: Optional[str] = None
    member_count: int = 0


class AdminOrganizationList(BaseModel):
    items: list[AdminOrganizationSummary]
    total: int
    page: int
    page_size: int


class AdminOrganizationDetail(BaseModel):
    organization: OrganizationOut
    owner: Optional[MemberOut] = None
    members: list[MemberOut]
    # Counts only: platform admins see metadata, never the companies' private content.
    counts: dict[str, int]


class OrganizationStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: OrganizationStatus
    reason: Annotated[str, Field(max_length=300)] = ""


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_id: Optional[int]
    action: str
    target_type: str
    target_id: Optional[int]
    organization_id: Optional[int]
    details: dict
    created_at: datetime
