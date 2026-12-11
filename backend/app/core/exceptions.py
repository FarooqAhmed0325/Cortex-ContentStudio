"""Domain errors. Services raise these; one handler in main.py turns them into JSON responses."""

from typing import Optional


class AppError(Exception):
    status_code: int = 500
    default_detail: str = "Internal server error"

    def __init__(self, detail: Optional[str] = None, headers: Optional[dict[str, str]] = None):
        self.detail = detail or self.default_detail
        self.headers = headers
        super().__init__(self.detail)


class BadRequestError(AppError):
    status_code = 400
    default_detail = "Bad request"


class UnauthorizedError(AppError):
    status_code = 401
    default_detail = "Not authenticated"

    def __init__(self, detail: Optional[str] = None):
        super().__init__(detail, headers={"WWW-Authenticate": "Bearer"})


class ForbiddenError(AppError):
    status_code = 403
    default_detail = "You do not have permission to do this"


class NotFoundError(AppError):
    status_code = 404
    default_detail = "Not found"


class ConflictError(AppError):
    status_code = 409
    default_detail = "The request conflicts with the current state"


class GoneError(AppError):
    status_code = 410
    default_detail = "This link is no longer valid"


class ValidationAppError(AppError):
    status_code = 422
    default_detail = "Invalid input"


# --- LLM errors: each has a clear status so the frontend can show a useful message ---


class LLMError(AppError):
    status_code = 502
    default_detail = "The AI provider failed to generate content"


class LLMConfigurationError(LLMError):
    status_code = 503
    default_detail = "The AI provider is not configured correctly"


class LLMRateLimitError(LLMError):
    status_code = 429
    default_detail = "The AI provider rate limit was reached. Please wait a moment and try again."


class LLMTimeoutError(LLMError):
    status_code = 504
    default_detail = "The AI provider took too long to respond. Please try again."


class LLMProviderError(LLMError):
    status_code = 502
    default_detail = "The AI provider returned an error. Please try again."


class LLMInvalidResponseError(LLMError):
    status_code = 502
    default_detail = "The AI provider returned an empty or invalid response. Please try again."
