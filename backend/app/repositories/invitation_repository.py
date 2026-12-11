from datetime import datetime
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.enums import InvitationStatus
from app.models.invitation import OrganizationInvitation


class InvitationRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, invitation: OrganizationInvitation) -> OrganizationInvitation:
        self.db.add(invitation)
        self.db.flush()
        return invitation

    def get_in_org(self, invitation_id: int, organization_id: int) -> Optional[OrganizationInvitation]:
        return self.db.scalar(
            select(OrganizationInvitation).where(
                OrganizationInvitation.id == invitation_id,
                OrganizationInvitation.organization_id == organization_id,
            )
        )

    def get_by_token_hash(self, token_hash: str, for_update: bool = False) -> Optional[OrganizationInvitation]:
        stmt = select(OrganizationInvitation).where(OrganizationInvitation.token_hash == token_hash)
        if for_update:
            stmt = stmt.with_for_update(of=OrganizationInvitation)
        return self.db.scalars(stmt).unique().first()

    def list_for_org(self, organization_id: int) -> list[OrganizationInvitation]:
        stmt = (
            select(OrganizationInvitation)
            .where(OrganizationInvitation.organization_id == organization_id)
            .order_by(OrganizationInvitation.created_at.desc(), OrganizationInvitation.id.desc())
        )
        return list(self.db.scalars(stmt).unique())

    def find_pending(self, organization_id: int, email: str) -> Optional[OrganizationInvitation]:
        return self.db.scalars(
            select(OrganizationInvitation).where(
                OrganizationInvitation.organization_id == organization_id,
                OrganizationInvitation.email == email,
                OrganizationInvitation.status == InvitationStatus.PENDING.value,
            )
        ).unique().first()

    def expire_overdue(self, organization_id: int, now: datetime) -> None:
        """Flip pending-but-overdue rows to 'expired' so the status shown to the owner is truthful
        and the one-pending-per-email rule does not block a fresh invitation."""
        self.db.execute(
            update(OrganizationInvitation)
            .where(
                OrganizationInvitation.organization_id == organization_id,
                OrganizationInvitation.status == InvitationStatus.PENDING.value,
                OrganizationInvitation.expires_at <= now,
            )
            .values(status=InvitationStatus.EXPIRED.value)
        )
        self.db.flush()
