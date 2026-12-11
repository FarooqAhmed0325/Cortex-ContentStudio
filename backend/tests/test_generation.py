"""Content generation with a mocked LLM."""

import pytest
from langchain_core.prompts import ChatPromptTemplate

from app.core.exceptions import (
    LLMConfigurationError,
    LLMProviderError,
    LLMRateLimitError,
    LLMTimeoutError,
)
from app.services.generation_service import clean_llm_output
from app.services.llm_adapter import GroqAdapter, get_llm_adapter
from tests.fakes import DEFAULT_RESPONSE
from tests.helpers import create_brand, generate, marketer

GENERATE_URL = "/api/v1/content/generate"


def payload(brand_id: int, **overrides):
    return {
        "brand_id": brand_id,
        "content_type": "blog",
        "tone": "informative",
        "topic": "Benefits of Artificial Intelligence",
        **overrides,
    }


def test_generate_saves_draft_with_original_and_editable_copy(client, fake_llm):
    headers = marketer(client)
    brand = create_brand(client, headers)

    draft = generate(client, headers, brand["id"], word_count=900, keywords="AI")

    assert draft["status"] == "DRAFT"
    assert draft["content_type"] == "blog"
    assert draft["tone"] == "informative"
    assert draft["brand_name"] == "TechPro"
    assert draft["creator_name"] == "Mia Marketer"
    assert draft["generated_content"] == DEFAULT_RESPONSE
    assert draft["final_content"] == DEFAULT_RESPONSE
    assert draft["generation_options"]["word_count"] == 900
    assert draft["template_id"] is not None

    # The saved draft can be fetched again from the database.
    fetched = client.get(f"/api/v1/content/{draft['id']}", headers=headers).json()
    assert fetched["generated_content"] == DEFAULT_RESPONSE


def test_prompt_sent_to_llm_uses_saved_brand_profile(client, fake_llm):
    headers = marketer(client)
    brand = create_brand(client, headers)
    generate(client, headers, brand["id"])

    assert len(fake_llm.calls) == 1
    call = fake_llm.calls[0]
    assert "TechPro" in call["human"]
    assert "Professional" in call["human"]
    assert "cheap, outdated" in call["human"]
    assert "Benefits of Artificial Intelligence" in call["human"]
    assert call["variables"]["tone"] == "informative"


@pytest.mark.parametrize(
    "extra",
    [
        {"content_type": "blog", "word_count": 500, "keywords": "ai"},
        {
            "content_type": "advertisement",
            "objective": "Sales",
            "platform": "Facebook",
            "call_to_action": "Buy now",
        },
        {"content_type": "caption", "platform": "Instagram", "hashtag_preference": "few"},
    ],
)
def test_all_three_content_types_generate(client, fake_llm, extra):
    headers = marketer(client)
    brand = create_brand(client, headers)
    draft = generate(client, headers, brand["id"], **extra)
    assert draft["content_type"] == extra["content_type"]
    assert fake_llm.calls[-1]["variables"]["brand_name"] == "TechPro"


def test_model_output_is_cleaned(client, fake_llm):
    fake_llm.response = "```markdown\n# Title\n\nBody\n```"
    headers = marketer(client)
    brand = create_brand(client, headers)
    assert generate(client, headers, brand["id"])["generated_content"] == "# Title\n\nBody"


def test_clean_llm_output_removes_reasoning_blocks():
    assert clean_llm_output("<think>hidden</think>\nVisible") == "Visible"
    assert clean_llm_output("plain") == "plain"


@pytest.mark.parametrize(
    "error, expected_status",
    [
        (LLMRateLimitError(), 429),
        (LLMTimeoutError(), 504),
        (LLMConfigurationError(), 503),
        (LLMProviderError(), 502),
    ],
)
def test_llm_failures_return_clear_errors_and_save_nothing(client, fake_llm, error, expected_status):
    headers = marketer(client)
    brand = create_brand(client, headers)
    fake_llm.error = error

    response = client.post(GENERATE_URL, json=payload(brand["id"]), headers=headers)

    assert response.status_code == expected_status
    assert response.json()["detail"]
    assert client.get("/api/v1/content", headers=headers).json()["total"] == 0  # no fake content stored


def test_empty_llm_response_is_an_error(client, fake_llm):
    fake_llm.response = "   \n  "
    headers = marketer(client)
    brand = create_brand(client, headers)
    response = client.post(GENERATE_URL, json=payload(brand["id"]), headers=headers)
    assert response.status_code == 502
    assert client.get("/api/v1/content", headers=headers).json()["total"] == 0


def test_missing_groq_key_gives_503_through_the_api(client):
    client.app.dependency_overrides[get_llm_adapter] = lambda: GroqAdapter(api_key="", model="any-model")
    headers = marketer(client)
    brand = create_brand(client, headers)
    response = client.post(GENERATE_URL, json=payload(brand["id"]), headers=headers)
    assert response.status_code == 503
    assert "GROQ_API_KEY" in response.json()["detail"]


def test_groq_adapter_checks_key_before_any_network_call():
    adapter = GroqAdapter(api_key="", model="any-model")
    prompt = ChatPromptTemplate.from_messages([("human", "hello {name}")])
    with pytest.raises(LLMConfigurationError):
        adapter.generate(prompt, {"name": "x"})


def test_generation_request_validation(client):
    headers = marketer(client)
    brand = create_brand(client, headers)
    assert client.post(GENERATE_URL, json=payload(brand["id"], topic="x"), headers=headers).status_code == 422
    assert client.post(GENERATE_URL, json=payload(brand["id"], tone="sarcastic"), headers=headers).status_code == 422
    assert client.post(GENERATE_URL, json=payload(brand["id"], content_type="poem"), headers=headers).status_code == 422
    assert client.post(GENERATE_URL, json=payload(brand["id"], word_count=5), headers=headers).status_code == 422
    assert client.post(GENERATE_URL, json=payload(99999), headers=headers).status_code == 404
