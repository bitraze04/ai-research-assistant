"""Language model errors. Messages are safe to show to API clients: they never
contain provider response bodies, prompts, or keys."""

from app.domain.exceptions.application_exception import ApplicationException


class LLMError(ApplicationException):
    status_code = 502
    code = "llm_error"
    message = "The language model request failed."


class LLMConfigurationError(LLMError):
    """The app is misconfigured (missing/invalid key, unknown model). Retrying won't help."""

    status_code = 503
    code = "llm_not_configured"
    message = "The language model is not configured correctly."


class LLMUnavailableError(LLMError):
    """Timeout, network failure or provider outage. Retrying later may help."""

    status_code = 503
    code = "llm_unavailable"
    message = "The language model is temporarily unavailable. Please try again."


class LLMRateLimitError(LLMError):
    status_code = 429
    code = "llm_rate_limited"
    message = "The language model rate limit was reached. Please wait and try again."

    def __init__(self, message: str | None = None, retry_after: str | None = None):
        super().__init__(message, headers={"Retry-After": retry_after} if retry_after else None)


class LLMResponseError(LLMError):
    """The model answered, but not in a usable form (empty, invalid JSON, ...)."""

    status_code = 502
    code = "llm_bad_response"
    message = "The language model returned an unusable response."
