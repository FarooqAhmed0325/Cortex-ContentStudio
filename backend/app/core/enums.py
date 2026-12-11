"""Allowed values for constrained columns. Stored as plain strings in the database."""

from enum import Enum


class Role(str, Enum):
    PLATFORM_ADMIN = "platform_admin"  # runs the platform; belongs to no organization
    OWNER = "owner"  # exactly one per organization
    MARKETER = "marketer"
    REVIEWER = "reviewer"


# The only roles an organization owner may hand out through an invitation.
INVITABLE_ROLES = (Role.MARKETER, Role.REVIEWER)


class OrganizationStatus(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    DEACTIVATED = "deactivated"


class InvitationStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REVOKED = "revoked"
    EXPIRED = "expired"


class ContentType(str, Enum):
    BLOG = "blog"
    ADVERTISEMENT = "advertisement"
    CAPTION = "caption"


class Tone(str, Enum):
    PROFESSIONAL = "professional"
    FRIENDLY = "friendly"
    FORMAL = "formal"
    PERSUASIVE = "persuasive"
    INFORMATIVE = "informative"
    CREATIVE = "creative"
    HUMOROUS = "humorous"


class DraftStatus(str, Enum):
    DRAFT = "DRAFT"
    IN_REVIEW = "IN_REVIEW"
    REVISION_REQUESTED = "REVISION_REQUESTED"
    APPROVED = "APPROVED"
    SCHEDULED = "SCHEDULED"


class ReviewDecision(str, Enum):
    APPROVED = "APPROVED"
    REVISION_REQUESTED = "REVISION_REQUESTED"


class CalendarStatus(str, Enum):
    SCHEDULED = "SCHEDULED"
    CANCELLED = "CANCELLED"


class ExportFormat(str, Enum):
    TXT = "txt"
    PDF = "pdf"
    DOCX = "docx"


def sql_in(enum_cls: type[Enum]) -> str:
    """Build the inside of a SQL IN (...) clause for a CHECK constraint."""
    return ", ".join(f"'{member.value}'" for member in enum_cls)
