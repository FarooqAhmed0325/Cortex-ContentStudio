import re

from sqlalchemy.orm import Session

from app.core.enums import DraftStatus
from app.core.exceptions import LLMInvalidResponseError, LLMProviderError
from app.models.draft import ContentDraft
from app.models.user import User
from app.repositories.draft_repository import DraftRepository
from app.repositories.template_repository import TemplateRepository
from app.schemas.generation import GenerateRequest
from app.services.brand_service import BrandService
from app.services.llm_adapter import LLMAdapter
from app.services.prompt_engine import PromptEngine

_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_WRAPPING_FENCE = re.compile(r"\A```[a-zA-Z]*\n(.*)\n```\Z", re.DOTALL)


def clean_llm_output(text: str) -> str:
    """Remove reasoning blocks and a wrapping code fence some models add."""
    text = _THINK_BLOCK.sub("", text).strip()
    match = _WRAPPING_FENCE.match(text)
    if match:
        text = match.group(1).strip()
    return text


class GenerationService:
    """Coordinates: brand lookup -> template -> prompt -> LLM -> saved draft."""

    def __init__(self, db: Session, llm: LLMAdapter, engine: PromptEngine | None = None):
        self.db = db
        self.llm = llm
        self.engine = engine or PromptEngine()
        self.brands = BrandService(db)
        self.templates = TemplateRepository(db)
        self.drafts = DraftRepository(db)

    def generate(self, user: User, request: GenerateRequest) -> ContentDraft:
        brand = self.brands.get_in_org(user, request.brand_id)

        template = self.templates.get_active(request.content_type.value)
        if template is None:
            raise LLMProviderError(
                f"No active prompt template for '{request.content_type.value}'. Restart the API to load templates."
            )

        prompt = self.engine.build_prompt(template.template_body)
        variables = self.engine.build_variables(brand, request)

        # A real provider call. If it fails an error is raised and nothing is saved:
        # we never store fake or placeholder content.
        raw_text = self.llm.generate(prompt, variables)
        text = clean_llm_output(raw_text)
        if not text:
            raise LLMInvalidResponseError()

        options = request.model_dump(
            mode="json",
            exclude={"brand_id", "content_type", "tone", "topic"},
            exclude_none=True,
        )
        draft = ContentDraft(
            organization_id=brand.organization_id,
            creator_id=user.id,
            brand_id=brand.id,
            template_id=template.id,
            title=request.topic[:120],
            content_type=request.content_type.value,
            tone=request.tone.value,
            topic=request.topic,
            generation_options=options,
            generated_content=text,  # original AI output, never edited
            final_content=text,  # editable copy
            status=DraftStatus.DRAFT.value,
        )
        self.drafts.add(draft)
        self.db.commit()
        return draft
