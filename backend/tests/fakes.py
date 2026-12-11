from typing import Any, Optional

from langchain_core.prompts import ChatPromptTemplate

from app.services.llm_adapter import LLMAdapter

DEFAULT_RESPONSE = "# Benefits of AI\n\nAI helps teams work faster.\n\n## Why it matters\n- Speed\n- Quality"


class FakeLLMAdapter(LLMAdapter):
    """Stands in for Groq. It renders the real prompt (so prompt bugs are caught) but never calls a network."""

    def __init__(self, response: str = DEFAULT_RESPONSE):
        self.response = response
        self.error: Optional[Exception] = None
        self.calls: list[dict[str, Any]] = []

    def generate(self, prompt: ChatPromptTemplate, variables: dict[str, Any]) -> str:
        if self.error is not None:
            raise self.error
        messages = prompt.format_messages(**variables)
        self.calls.append(
            {
                "system": messages[0].content,
                "human": messages[1].content,
                "variables": variables,
            }
        )
        return self.response


class CapturingEmailProvider:
    """Records emails instead of sending them. `fail=True` simulates a broken mail server."""

    def __init__(self, fail: bool = False):
        self.sent: list[dict[str, str]] = []
        self.fail = fail

    def send(self, *, to: str, subject: str, text_body: str):
        from app.services.email_service import EmailResult

        if self.fail:
            return EmailResult(sent=False, error="simulated failure")
        self.sent.append({"to": to, "subject": subject, "body": text_body})
        return EmailResult(sent=True)
