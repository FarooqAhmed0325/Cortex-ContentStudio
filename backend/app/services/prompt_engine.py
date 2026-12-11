"""Prompt template engine.

Turns a brand profile + a generation request into a LangChain ChatPromptTemplate.
It never talks to the LLM and never touches the database; it only builds prompts.
"""

from pathlib import Path
from typing import Optional

from langchain_core.prompts import ChatPromptTemplate

from app.core.enums import ContentType
from app.models.brand import BrandProfile
from app.schemas.generation import GenerateRequest, HashtagPreference

TEMPLATE_DIR = Path(__file__).resolve().parents[1] / "templates"
NOT_SPECIFIED = "Not specified"

TEMPLATE_NAMES = {
    ContentType.BLOG.value: "Blog article",
    ContentType.ADVERTISEMENT.value: "Advertisement copy",
    ContentType.CAPTION.value: "Social media caption",
}

TONE_GUIDANCE = {
    "professional": "Authoritative, polished and credible. Clear and confident, with no slang.",
    "friendly": "Warm, approachable and conversational, like a helpful colleague.",
    "formal": "Respectful, precise and well structured. No contractions, slang or casual phrasing.",
    "persuasive": "Compelling and benefit-led. Build desire with honest, specific reasons to act.",
    "informative": "Clear, factual and educational. Explain ideas plainly and favour accuracy over hype.",
    "creative": "Imaginative and vivid, with fresh phrasing and original ideas, while staying clear.",
    "humorous": "Light, witty and playful. Use tasteful humour that never undermines the message.",
}

HASHTAG_GUIDANCE = {
    HashtagPreference.NONE.value: "Do not include any hashtags.",
    HashtagPreference.FEW.value: "Include 3 to 5 relevant hashtags at the end.",
    HashtagPreference.MANY.value: "Include 8 to 12 relevant hashtags at the end.",
}

# Keys are lower-case platform names.
AD_PLATFORM_GUIDANCE = {
    "google ads": "Search ads: headlines up to 30 characters and descriptions up to 90 characters. Be concise.",
    "facebook": "Feed ad: a short, scannable primary text with one clear benefit and one call to action.",
    "instagram": "Visual-first platform: short, punchy copy that complements an image or video.",
    "linkedin": "Professional audience: lead with business value and credibility.",
    "x": "Very short copy (under 280 characters) that grabs attention immediately.",
    "tiktok": "Casual, high-energy and hook-first; written to be spoken or shown on screen.",
}

CAPTION_PLATFORM_GUIDANCE = {
    "instagram": "Open with a strong first line. Short paragraphs, line breaks, and emojis only if they fit the brand.",
    "facebook": "Conversational and community-oriented; a few short paragraphs at most.",
    "linkedin": "Professional and insightful; open with a hook and keep emojis minimal.",
    "x": "Must be under 280 characters including hashtags.",
    "tiktok": "Very short and punchy, with a hook in the first few words.",
}


def _platform_key(platform: Optional[str]) -> str:
    key = (platform or "").strip().lower()
    if key in {"x", "twitter", "x (twitter)", "x/twitter"}:
        return "x"
    return key


def _or_default(value: Optional[str], default: str = NOT_SPECIFIED) -> str:
    value = (value or "").strip()
    return value or default


def load_template_file(content_type: str) -> str:
    """Read the default template text for a content type from app/templates/."""
    return (TEMPLATE_DIR / f"{content_type}.txt").read_text(encoding="utf-8")


def load_system_prompt() -> str:
    return (TEMPLATE_DIR / "system.txt").read_text(encoding="utf-8")


class PromptEngine:
    def __init__(self, system_prompt: Optional[str] = None):
        self.system_prompt = system_prompt or load_system_prompt()

    def build_prompt(self, template_body: str) -> ChatPromptTemplate:
        """Combine the shared system rules with a content-type template (LCEL-ready)."""
        return ChatPromptTemplate.from_messages(
            [("system", self.system_prompt), ("human", template_body)]
        )

    def build_variables(self, brand: BrandProfile, request: GenerateRequest) -> dict[str, str]:
        """Collect every value any template may use. Missing values become 'Not specified'.

        User-supplied text is passed as variable *values*, so braces or other
        special characters in it can never break the template."""
        platform_key = _platform_key(request.platform)
        guidance_map = (
            AD_PLATFORM_GUIDANCE
            if request.content_type == ContentType.ADVERTISEMENT
            else CAPTION_PLATFORM_GUIDANCE
        )
        if request.platform:
            platform_guidance = guidance_map.get(
                platform_key, f"Follow the usual conventions and best practices of {request.platform}."
            )
        else:
            platform_guidance = "No specific platform: write platform-neutral copy."

        hashtag_pref = (request.hashtag_preference or HashtagPreference.FEW).value

        return {
            # Brand profile
            "brand_name": brand.brand_name,
            "industry": _or_default(brand.industry),
            "brand_description": _or_default(brand.description),
            "brand_voice": _or_default(brand.brand_voice),
            "brand_personality": _or_default(brand.personality),
            "writing_style": _or_default(brand.writing_style),
            "preferred_words": _or_default(brand.preferred_words, "None"),
            "avoided_words": _or_default(brand.avoided_words, "None"),
            # Tone
            "tone": request.tone.value,
            "tone_guidance": TONE_GUIDANCE[request.tone.value],
            # Brief
            "topic": request.topic,
            "product_description": _or_default(request.product_description),
            "audience": _or_default(request.audience or brand.target_audience, "General audience"),
            "additional_instructions": _or_default(request.additional_instructions, "None"),
            # Blog
            "word_count": str(request.word_count or ""),
            "keywords": _or_default(request.keywords, "None"),
            # Advertisement / caption
            "objective": _or_default(request.objective),
            "platform": _or_default(request.platform),
            "platform_guidance": platform_guidance,
            "call_to_action": _or_default(request.call_to_action),
            "hashtag_guidance": HASHTAG_GUIDANCE[hashtag_pref],
        }
