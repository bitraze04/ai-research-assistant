"""LLMProvider for any OpenAI-compatible chat completions API (Groq, Gemini, OpenAI, ...)."""

import logging
import time

import httpx
import openai

from app.ai.llm.base import (
    ChatMessage,
    LLMConfigurationError,
    LLMError,
    LLMRateLimitError,
    LLMResponseError,
    LLMResult,
    LLMUnavailableError,
)

logger = logging.getLogger(__name__)


class OpenAICompatibleProvider:
    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model: str,
        timeout_seconds: float = 60.0,
        max_retries: int = 2,
        default_temperature: float = 0.3,
        default_max_output_tokens: int = 2048,
        http_client: httpx.Client | None = None,
    ):
        if not api_key:
            raise LLMConfigurationError("No LLM API key is configured. Set LLM_API_KEY in .env.")
        self._model = model
        self._base_url = base_url
        self._default_temperature = default_temperature
        self._default_max_output_tokens = default_max_output_tokens
        # The SDK retries timeouts, connection errors, 429 and 5xx with backoff.
        self._client = openai.OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout_seconds,
            max_retries=max_retries,
            http_client=http_client,
        )

    @property
    def name(self) -> str:
        host = httpx.URL(self._base_url).host
        return host.removeprefix("api.") or "openai-compatible"

    @property
    def model(self) -> str:
        return self._model

    def complete(
        self,
        messages: list[ChatMessage],
        *,
        max_output_tokens: int | None = None,
        temperature: float | None = None,
        json_mode: bool = False,
    ) -> LLMResult:
        kwargs: dict = {
            "model": self._model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "max_tokens": max_output_tokens or self._default_max_output_tokens,
            "temperature": self._default_temperature if temperature is None else temperature,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        started = time.perf_counter()
        try:
            response = self._client.chat.completions.create(**kwargs)
        except openai.APIError as exc:
            raise self._translate_error(exc) from exc
        latency_ms = int((time.perf_counter() - started) * 1000)

        if not response.choices:
            raise LLMResponseError("The language model returned no choices.")
        choice = response.choices[0]
        content = (choice.message.content or "").strip()
        usage = response.usage
        return LLMResult(
            content=content,
            model=response.model or self._model,
            input_tokens=getattr(usage, "prompt_tokens", 0) or 0,
            output_tokens=getattr(usage, "completion_tokens", 0) or 0,
            latency_ms=latency_ms,
            finish_reason=choice.finish_reason,
        )

    def _translate_error(self, exc: openai.APIError) -> LLMError:
        # Log the type and status only; provider bodies may echo prompt content.
        status = getattr(exc, "status_code", None)
        logger.warning("LLM request failed: %s (status=%s, model=%s)", type(exc).__name__, status, self._model)

        if isinstance(exc, (openai.AuthenticationError, openai.PermissionDeniedError)):
            return LLMConfigurationError("The LLM provider rejected the API key. Check LLM_API_KEY.")
        if isinstance(exc, openai.NotFoundError):
            return LLMConfigurationError(
                f"The model '{self._model}' is not available from the provider. Check LLM_MODEL."
            )
        if isinstance(exc, openai.RateLimitError):
            retry_after = exc.response.headers.get("retry-after") if exc.response is not None else None
            return LLMRateLimitError(retry_after=retry_after)
        if isinstance(exc, (openai.APITimeoutError, openai.APIConnectionError, openai.InternalServerError)):
            return LLMUnavailableError()
        if isinstance(exc, (openai.BadRequestError, openai.UnprocessableEntityError)):
            return LLMError("The language model rejected the request.")
        return LLMUnavailableError()
