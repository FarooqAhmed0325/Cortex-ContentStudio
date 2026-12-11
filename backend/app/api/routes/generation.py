from fastapi import APIRouter, status

from app.core.dependencies import DbSession, LLMDep, ContentCreator
from app.schemas.draft import DraftOut
from app.schemas.generation import GenerateRequest
from app.services.generation_service import GenerationService

router = APIRouter(prefix="/content", tags=["generation"])


@router.post("/generate", response_model=DraftOut, status_code=status.HTTP_201_CREATED)
def generate_content(payload: GenerateRequest, user: ContentCreator, db: DbSession, llm: LLMDep) -> DraftOut:
    """Generate content with the configured LLM and save it as a draft.

    Declared as a normal `def` so FastAPI runs it in a worker thread; the slow
    network call to the LLM does not block other requests."""
    draft = GenerationService(db, llm).generate(user, payload)
    return DraftOut.model_validate(draft)
