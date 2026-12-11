"""Keeps the prompt_templates table in sync with the template files in app/templates/."""

import logging

from sqlalchemy.orm import Session

from app.core.enums import ContentType
from app.repositories.template_repository import TemplateRepository
from app.services.prompt_engine import TEMPLATE_NAMES, load_template_file

logger = logging.getLogger(__name__)


def sync_templates_from_files(db: Session) -> None:
    """Ensure there is an active template for every content type.

    If a template file changed since the active version was stored, a new
    version is published. Existing drafts keep pointing at the version that
    generated them."""
    repo = TemplateRepository(db)
    for content_type in ContentType:
        body = load_template_file(content_type.value)
        active = repo.get_active(content_type.value)
        if active is None or active.template_body != body:
            template = repo.publish_version(content_type.value, TEMPLATE_NAMES[content_type.value], body)
            logger.info("Published %s prompt template v%s", content_type.value, template.version)
    db.commit()
