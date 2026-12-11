from fastapi import APIRouter

from app.core.dependencies import OrgMember, DbSession
from app.repositories.template_repository import TemplateRepository
from app.schemas.template import TemplateOut

router = APIRouter(prefix="/templates", tags=["templates"])


@router.get("", response_model=list[TemplateOut])
def list_templates(_user: OrgMember, db: DbSession) -> list[TemplateOut]:
    """Active prompt templates (read-only)."""
    return [TemplateOut.model_validate(t) for t in TemplateRepository(db).list_active()]
