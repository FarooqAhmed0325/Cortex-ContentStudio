from fastapi import APIRouter

from app.core.dependencies import OrgMember, DbSession
from app.schemas.dashboard import DashboardOut
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardOut)
def get_dashboard(user: OrgMember, db: DbSession) -> DashboardOut:
    return DashboardService(db).build(user)
