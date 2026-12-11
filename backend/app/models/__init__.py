"""Importing every model here makes sure SQLAlchemy and Alembic see all tables."""

from app.models.audit import AuditLog
from app.models.brand import BrandProfile
from app.models.calendar import CalendarEvent
from app.models.draft import ContentDraft
from app.models.export import ExportRecord
from app.models.invitation import OrganizationInvitation
from app.models.organization import Organization
from app.models.review import ReviewRecord
from app.models.template import PromptTemplate
from app.models.user import User

__all__ = [
    "AuditLog",
    "Organization",
    "OrganizationInvitation",
    "BrandProfile",
    "CalendarEvent",
    "ContentDraft",
    "ExportRecord",
    "PromptTemplate",
    "ReviewRecord",
    "User",
]
