"""LLM provider adapter.

All provider-specific code lives in this file. The rest of the app only knows the
`LLMAdapter` interface, so another provider (for example Gemini) can be added by
writing one more subclass and changing `_build_default_adapter`.
"""

import logging
from abc import ABC, abstractmethod
from functools import lru_cache
from typing import Any, Optional

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from app.config import get_settings
from app.core.exceptions import (
    LLMConfigurationError,
    LLMError,
    LLMInvalidResponseError,
    LLMProviderError,
    LLMRateLimitError,
    LLMTimeoutError,
)

logger = logging.getLogger(__name__)


class LLMAdapter(ABC):
    @abstractmethod
    def generate(self, prompt: ChatPromptTemplate, variables: dict[str, Any]) -> str:
        """Run the prompt with the given variables and return the generated text.

        Must raise a subclass of `LLMError` on any failure."""


class GroqAdapter(LLMAdapter):
    """Groq through LangChain's ChatGroq, using an LCEL chain: prompt | model | parser."""

    def __init__(
        self,
        api_key: str,
        model: str,
        temperature: float = 0.7,
        timeout: float = 60.0,
        max_tokens: Optional[int] = 8192,
        max_retries: int = 1,
    ):
        self._api_key = api_key
        self._model_name = model
        self._temperature = temperature
        self._timeout = timeout
        self._max_tokens = max_tokens
        self._max_retries = max_retries
        self._chat_model: Any = None

    def _get_chat_model(self) -> Any:
        if not self._api_key:
            raise LLMConfigurationError(
                "GROQ_API_KEY is not set on the server. Add it to backend/.env and restart the API."
            )
        if self._chat_model is None:
            # Imported lazily so the app (and tests) start without a provider key.
            from langchain_groq import ChatGroq

            self._chat_model = ChatGroq(
                model=self._model_name,
                api_key=self._api_key,
                temperature=self._temperature,
                timeout=self._timeout,
                max_tokens=self._max_tokens,
                max_retries=self._max_retries,
            )
        return self._chat_model

    def generate(self, prompt: ChatPromptTemplate, variables: dict[str, Any]) -> str:
        model = self._get_chat_model()
        chain = prompt | model | StrOutputParser()
        try:
            text = chain.invoke(variables)
        except LLMError:
            raise
        except Exception as exc:  # translate provider errors into our own
            logger.exception("Groq generation failed")
            raise self._translate_error(exc) from exc
        if not isinstance(text, str) or not text.strip():
            raise LLMInvalidResponseError()
        return text

    @staticmethod
    def _translate_error(exc: Exception) -> LLMError:
        try:
            import groq
        except ImportError:  # pragma: no cover
            groq = None  # type: ignore[assignment]

        if groq is not None:
            # APITimeoutError is a subclass of APIConnectionError, so check it first.
            if isinstance(exc, groq.APITimeoutError):
                return LLMTimeoutError()
            if isinstance(exc, groq.RateLimitError):
                return LLMRateLimitError()
            if isinstance(exc, (groq.AuthenticationError, groq.PermissionDeniedError)):
                return LLMConfigurationError("Groq rejected the configured API key. Check GROQ_API_KEY.")
            if isinstance(exc, groq.APIConnectionError):
                return LLMProviderError("Could not reach the Groq API. Check the server's internet connection.")
            if isinstance(exc, groq.APIStatusError):
                return LLMProviderError(
                    f"The Groq API returned an error (HTTP {exc.status_code}). "
                    "If this persists, check that GROQ_MODEL is a currently available model."
                )
        if isinstance(exc, TimeoutError):
            return LLMTimeoutError()
        return LLMProviderError()


@lru_cache
def _build_default_adapter() -> LLMAdapter:
    settings = get_settings()
    return GroqAdapter(
        api_key=settings.groq_api_key,
        model=settings.groq_model,
        temperature=settings.llm_temperature,
        timeout=settings.llm_timeout_seconds,
        max_tokens=settings.llm_max_tokens,
        max_retries=settings.llm_max_retries,
    )


def get_llm_adapter() -> LLMAdapter:
    """FastAPI dependency. Tests override this with a fake adapter."""
    return _build_default_adapter()
