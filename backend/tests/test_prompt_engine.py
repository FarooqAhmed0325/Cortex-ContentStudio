"""Prompt construction: no LLM, no database."""

import pytest

from app.core.enums import ContentType
from app.models.brand import BrandProfile
from app.schemas.generation import GenerateRequest
from app.services.prompt_engine import PromptEngine, load_template_file


@pytest.fixture()
def brand() -> BrandProfile:
    return BrandProfile(
        owner_id=1,
        brand_name="TechPro",
        industry="Technology",
        description="Gadgets for students",
        brand_voice="Professional",
        personality="Friendly",
        target_audience="Students",
        writing_style="Simple and informative",
        preferred_words="innovative, reliable",
        avoided_words="cheap, outdated",
    )


def render(brand: BrandProfile, **request_fields) -> tuple[str, str]:
    request = GenerateRequest(brand_id=1, **request_fields)
    engine = PromptEngine()
    prompt = engine.build_prompt(load_template_file(request.content_type.value))
    system, human = prompt.format_messages(**engine.build_variables(brand, request))
    return system.content, human.content


def test_blog_prompt_contains_brand_tone_and_brief(brand):
    _, human = render(
        brand,
        content_type="blog",
        tone="informative",
        topic="Benefits of Artificial Intelligence",
        word_count=1200,
        keywords="AI, automation",
    )
    for expected in [
        "TechPro",
        "Technology",
        "Professional",
        "Friendly",
        "Simple and informative",
        "innovative, reliable",
        "cheap, outdated",
        "Benefits of Artificial Intelligence",
        "informative",
        "about 1200 words",
        "AI, automation",
        "Students",  # falls back to the brand's target audience
    ]:
        assert expected in human, expected


def test_audience_in_request_overrides_brand_audience(brand):
    _, human = render(brand, content_type="blog", tone="formal", topic="Cloud basics", audience="CTOs")
    assert "CTOs" in human
    assert "Target audience: Students" not in human


def test_system_prompt_sets_global_rules(brand):
    system, _ = render(brand, content_type="caption", tone="friendly", topic="New launch")
    assert "words or terms to avoid" in system
    assert "Output only the finished content" in system


def test_advertisement_prompt_uses_ad_fields(brand):
    _, human = render(
        brand,
        content_type="advertisement",
        tone="persuasive",
        topic="Noise-cancelling headphones",
        objective="Drive sales",
        platform="Google Ads",
        call_to_action="Shop now",
    )
    assert "Drive sales" in human
    assert "Google Ads" in human
    assert "30 characters" in human  # platform-specific guidance
    assert "Shop now" in human
    assert "Headline" in human


def test_caption_prompt_hashtag_preferences(brand):
    _, none = render(brand, content_type="caption", tone="friendly", topic="Summer sale", hashtag_preference="none")
    _, many = render(brand, content_type="caption", tone="friendly", topic="Summer sale", hashtag_preference="many")
    _, default = render(brand, content_type="caption", tone="friendly", topic="Summer sale")
    assert "Do not include any hashtags" in none
    assert "8 to 12" in many
    assert "3 to 5" in default


def test_x_platform_gets_character_limit_guidance(brand):
    _, human = render(brand, content_type="caption", tone="humorous", topic="Launch day", platform="X (Twitter)")
    assert "280 characters" in human


def test_each_tone_changes_the_prompt(brand):
    prompts = {
        tone: render(brand, content_type="blog", tone=tone, topic="Same topic here")[1]
        for tone in ["professional", "friendly", "formal", "persuasive", "informative", "creative", "humorous"]
    }
    assert len(set(prompts.values())) == 7


def test_templates_are_distinct_per_content_type():
    bodies = {ct: load_template_file(ct.value) for ct in ContentType}
    assert len(set(bodies.values())) == 3
    assert "Markdown" in bodies[ContentType.BLOG]
    assert "Headline" in bodies[ContentType.ADVERTISEMENT]
    assert "caption" in bodies[ContentType.CAPTION].lower()


def test_user_text_with_braces_cannot_break_the_template(brand):
    _, human = render(
        brand,
        content_type="blog",
        tone="formal",
        topic="Use {curly} braces and {brand_name} literally",
        additional_instructions="{{double}} and {unknown}",
    )
    assert "{curly}" in human
    assert "{brand_name} literally" in human  # not substituted a second time
    assert "{unknown}" in human


def test_missing_optional_values_become_not_specified():
    bare = BrandProfile(owner_id=1, brand_name="Bare", brand_voice="Plain")
    _, human = render(bare, content_type="blog", tone="formal", topic="Plain topic here")
    assert "Not specified" in human
    assert "General audience" in human
