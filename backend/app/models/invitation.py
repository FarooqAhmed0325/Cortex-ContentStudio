from datetime import datetime
from typing import Optional

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import INVITABLE_ROLES, InvitationStatus, sql_in
from app.core.time import utcnow
from app.database.base import Base
from app.models.organization import Organization


class OrganizationInvitation(Base):
    """An invitation to join one organization with one fixed role.

    Only the SHA-256 hash of the token is stored; the raw token exists only in the link
    that is emailed / shown once to the owner."""

    __tablename__ = "organization_invitations"
    __table_args__ = (
        CheckConstraint(
            "role IN (" + ", ".join(f"'{r.value}'" for r in INVITABLE_ROLES) + ")",
            name="ck_invitations_role",
        ),
        CheckConstraint(f"status IN ({sql_in(InvitationStatus)})", name="ck_invitations_status"),
        # No two pending invitations for the same email inside one organization.
        Index(
            "uq_invitation_one_pending_per_email",
            "organization_id",
            "email",
            unique=True,
            postgresql_where=text("status = 'pending'"),
            sqlite_where=text("status = 'pending'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    email: Mapped[str] = mapped_column(String(255), index=True)
    role: Mapped[str] = mapped_column(String(20))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    status: Mapped[str] = mapped_column(String(20), default=InvitationStatus.PENDING.value)
    invited_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    accepted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    accepted_user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now()
    )

    organization: Mapped[Organization] = relationship(lazy="joined")

    @property
    def organization_name(self) -> str:
        return self.organization.name if self.organization else ""
