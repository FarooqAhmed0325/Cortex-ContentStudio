"""Team management for an organization owner. Every query is scoped to the owner's organization,
which is read from the authenticated user, never from the request."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.enums import InvitationStatus, Role
from app.core.exceptions import ConflictError, NotFoundError
from app.core.time import utcnow
from app.models.invitation import OrganizationInvitation
from app.models.user import User
from app.repositories.brand_repository import BrandRepository
from app.repositories.draft_repository import DraftRepository
from app.repositories.invitation_repository import InvitationRepository
from app.repositories.user_repository import UserRepository
from app.schemas.organization import InvitationOut, MemberOut, OrganizationOut, TeamOut, TeamStats
from app.services.audit_service import AuditService


class TeamService:
    def __init__(self, db: Session):
        self.db = db
        self.users = UserRepository(db)
        self.invitations = InvitationRepository(db)
        self.brands = BrandRepository(db)
        self.drafts = DraftRepository(db)
        self.audit = AuditService(db)

    def overview(self, owner: User) -> TeamOut:
        org_id = self._org_id(owner)
        self.invitations.expire_overdue(org_id, utcnow())
        self.db.commit()  # persist the 'expired' flips so what the owner sees is what is stored

        members = self.users.list_for_org(org_id)
        invitations = self.invitations.list_for_org(org_id)
        roles = self.users.count_by_role_for_org(org_id)
        pending = self.db.scalar(
            select(func.count())
            .select_from(OrganizationInvitation)
            .where(
                OrganizationInvitation.organization_id == org_id,
                OrganizationInvitation.status == InvitationStatus.PENDING.value,
            )
        )
        stats = TeamStats(
            members=sum(roles.values()),
            owners=roles.get(Role.OWNER.value, 0),
            marketers=roles.get(Role.MARKETER.value, 0),
            reviewers=roles.get(Role.REVIEWER.value, 0),
            pending_invitations=pending or 0,
            brands=self.brands.count_for_org(org_id),
            content_items=sum(self.drafts.count_by_status(org_id).values()),
        )
        return TeamOut(
            organization=OrganizationOut.model_validate(owner.organization),
            members=[MemberOut.model_validate(m) for m in members],
            invitations=[InvitationOut.model_validate(i) for i in invitations],
            stats=stats,
        )

    def set_member_active(self, owner: User, member_id: int, active: bool) -> User:
        org_id = self._org_id(owner)
        # Looked up WITH the owner's organization: an employee of another company is "not found".
        member = self.users.get_in_org(member_id, org_id)
        if member is None:
            raise NotFoundError("Team member not found")
        if member.id == owner.id or member.role == Role.OWNER.value:
            raise ConflictError("The organization owner cannot be deactivated")
        if member.is_active == active:
            return member
        member.is_active = active
        self.audit.record(
            action="member.reactivated" if active else "member.deactivated",
            actor_id=owner.id,
            target_type="user",
            target_id=member.id,
            organization_id=org_id,
            details={"email": member.email, "role": member.role},
        )
        self.db.commit()
        return member

    @staticmethod
    def _org_id(owner: User) -> int:
        assert owner.organization_id is not None
        return owner.organization_id
