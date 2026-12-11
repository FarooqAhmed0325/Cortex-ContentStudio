"""Platform admin area. There is no public way to become a platform admin
(see `python -m app.cli create-platform-admin`)."""

from typing import Annotated, Optional

from fastapi import APIRouter, Query

from app.core.dependencies import AdminUser, DbSession
from app.core.enums import OrganizationStatus
from app.schemas.organization import (
    AdminOrganizationDetail,
    AdminOrganizationList,
    AdminStats,
    AuditLogOut,
    OrganizationStatusUpdate,
)
from app.services.admin_service import AdminService

router = APIRouter(prefix="/admin", tags=["platform-admin"])


@router.get("/stats", response_model=AdminStats)
def stats(_admin: AdminUser, db: DbSession) -> AdminStats:
    return AdminService(db).stats()


@router.get("/organizations", response_model=AdminOrganizationList)
def list_organizations(
    _admin: AdminUser,
    db: DbSession,
    search: Annotated[Optional[str], Query(max_length=100)] = None,
    status: Optional[OrganizationStatus] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> AdminOrganizationList:
    return AdminService(db).list_organizations(
        search=search.strip() if search else None,
        status=status.value if status else None,
        page=page,
        page_size=page_size,
    )


@router.get("/organizations/{organization_id}", response_model=AdminOrganizationDetail)
def organization_detail(organization_id: int, _admin: AdminUser, db: DbSession) -> AdminOrganizationDetail:
    return AdminService(db).detail(organization_id)


@router.patch("/organizations/{organization_id}/status", response_model=AdminOrganizationDetail)
def change_status(
    organization_id: int, payload: OrganizationStatusUpdate, admin: AdminUser, db: DbSession
) -> AdminOrganizationDetail:
    return AdminService(db).set_status(admin, organization_id, payload.status, payload.reason)


@router.get("/audit-logs", response_model=list[AuditLogOut])
def audit_logs(
    _admin: AdminUser, db: DbSession, limit: Annotated[int, Query(ge=1, le=200)] = 50
) -> list[AuditLogOut]:
    return AdminService(db).audit_logs(limit)
