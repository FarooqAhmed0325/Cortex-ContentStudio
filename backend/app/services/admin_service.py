"""Platform admin: organization/employee METADATA only.

Admins can list organizations, see who belongs to them and change an organization's status.
They cannot reach brands, content, reviews, calendars or exports: those endpoints require an
organization role, and nothing here returns anything but counts."""

from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.enums import InvitationStatus, OrganizationStatus, Role
from app.core.exceptions import NotFoundError
from app.models.brand import BrandProfile
from app.models.draft import ContentDraft
from app.models.invitation import OrganizationInvitation
from app.models.user import User
from app.repositories.audit_repository import AuditRepository
from app.repositories.organization_repository import OrganizationRepository
from app.repositories.user_repository import UserRepository
from app.schemas.organization import (
    AdminOrganizationDetail,
    AdminOrganizationList,
    AdminOrganizationSummary,
    AdminStats,
    AuditLogOut,
    MemberOut,
    OrganizationOut,
)
from app.services.audit_service import AuditService


class AdminService:
    def __init__(self, db: Session):
        self.db = db
        self.organizations = OrganizationRepository(db)
        self.users = UserRepository(db)
        self.audit = AuditService(db)
        self.audit_repo = AuditRepository(db)

    def stats(self) -> AdminStats:
        by_status = self.organizations.count_by_status()
        roles = self.users.count_by_role()
        pending = self.db.scalar(
            select(func.count())
            .select_from(OrganizationInvitation)
            .where(OrganizationInvitation.status == InvitationStatus.PENDING.value)
        )
        content_total = self.db.scalar(select(func.count()).select_from(ContentDraft))
        return AdminStats(
            organizations_total=sum(by_status.values()),
            organizations_by_status={s.value: by_status.get(s.value, 0) for s in OrganizationStatus},
            users_total=sum(v for r, v in roles.items() if r != Role.PLATFORM_ADMIN.value),
            owners=roles.get(Role.OWNER.value, 0),
            marketers=roles.get(Role.MARKETER.value, 0),
            reviewers=roles.get(Role.REVIEWER.value, 0),
            content_total=content_total or 0,
            pending_invitations=pending or 0,
        )

    def list_organizations(
        self, *, search: Optional[str], status: Optional[str], page: int, page_size: int
    ) -> AdminOrganizationList:
        orgs, total = self.organizations.search(
            search=search, status=status, limit=page_size, offset=(page - 1) * page_size
        )
        members = self.users.list_for_orgs([o.id for o in orgs])
        items = []
        for org in orgs:
            org_members = [m for m in members if m.organization_id == org.id]
            owner = next((m for m in org_members if m.role == Role.OWNER.value), None)
            items.append(
                AdminOrganizationSummary(
                    **OrganizationOut.model_validate(org).model_dump(),
                    owner_name=owner.name if owner else None,
                    owner_email=owner.email if owner else None,
                    member_count=len(org_members),
                )
            )
        return AdminOrganizationList(items=items, total=total, page=page, page_size=page_size)

    def detail(self, org_id: int) -> AdminOrganizationDetail:
        org = self.organizations.get(org_id)
        if org is None:
            raise NotFoundError("Organization not found")
        members = self.users.list_for_org(org_id)
        owner = next((m for m in members if m.role == Role.OWNER.value), None)
        counts = {
            "members": len(members),
            "brands": self.db.scalar(
                select(func.count()).select_from(BrandProfile).where(BrandProfile.organization_id == org_id)
            )
            or 0,
            "content_items": self.db.scalar(
                select(func.count()).select_from(ContentDraft).where(ContentDraft.organization_id == org_id)
            )
            or 0,
            "pending_invitations": self.db.scalar(
                select(func.count())
                .select_from(OrganizationInvitation)
                .where(
                    OrganizationInvitation.organization_id == org_id,
                    OrganizationInvitation.status == InvitationStatus.PENDING.value,
                )
            )
            or 0,
        }
        return AdminOrganizationDetail(
            organization=OrganizationOut.model_validate(org),
            owner=MemberOut.model_validate(owner) if owner else None,
            members=[MemberOut.model_validate(m) for m in members],
            counts=counts,
        )

    def set_status(self, admin: User, org_id: int, status: OrganizationStatus, reason: str) -> AdminOrganizationDetail:
        org = self.organizations.get(org_id)
        if org is None:
            raise NotFoundError("Organization not found")
        previous = org.status
        if previous != status.value:
            org.status = status.value
            self.audit.record(
                action="organization.status_changed",
                actor_id=admin.id,
                target_type="organization",
                target_id=org.id,
                organization_id=org.id,
                details={"from": previous, "to": status.value, "reason": reason},
            )
            self.db.commit()
        return self.detail(org_id)

    def audit_logs(self, limit: int = 50) -> list[AuditLogOut]:
        return [AuditLogOut.model_validate(e) for e in self.audit_repo.recent(limit)]
