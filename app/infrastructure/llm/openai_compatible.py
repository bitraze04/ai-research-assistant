"""ILLMProvider for any OpenAI-compatible chat completions API (Groq, Gemini, OpenAI, ...)."""

import logging
import time
from typing import Literal

import httpx
import openai

from app.domain.exceptions.llm import (
    LLMConfigurationError,
    LLMError,
    LLMRateLimitError,
    LLMResponseError,
    LLMUnavailableError,
)
from app.domain.interfaces.llm_provider import ChatMessage, ILLMProvider, LLMResult, ToolCall, ToolSpec

logger = logging.getLogger(__name__)

# Groq checks the model's tool calls itself and fails the request if one is malformed.
INVALID_TOOL_CALL = "tool_use_failed"


def _to_wire(message: ChatMessage) -> dict:
    """Convert a ChatMessage to the OpenAI chat completions message format."""
    if message.role == "tool":
        return {"role": "tool", "tool_call_id": message.tool_call_id, "content": message.content}
    if message.role == "assistant" and message.tool_calls:
        return {
            "role": "assistant",
            "content": message.content or None,
            "tool_calls": [
                {"id": tc.id, "type": "function", "function": {"name": tc.name, "arguments": tc.arguments}}
                for tc in message.tool_calls
            ],
        }
    return {"role": message.role, "content": message.content}


class OpenAICompatibleProvider(ILLMProvider):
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
        tools: list[ToolSpec] | None = None,
        tool_choice: Literal["auto", "none"] = "auto",
    ) -> LLMResult:
        kwargs: dict = {
            "model": self._model,
            "messages": [_to_wire(m) for m in messages],
            "max_tokens": max_output_tokens or self._default_max_output_tokens,
            "temperature": self._default_temperature if temperature is None else temperature,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        if tools:
            kwargs["tools"] = [
                {"type": "function", "function": {"name": t.name, "description": t.description, "parameters": t.parameters}}
                for t in tools
            ]
            kwargs["tool_choice"] = tool_choice

        started = time.perf_counter()
        try:
            try:
                response = self._client.chat.completions.create(**kwargs)
            except openai.BadRequestError as exc:
                if exc.code != INVALID_TOOL_CALL:
                    raise
                # The model's own mistake, not ours: another attempt usually works.
                logger.info("The model wrote an invalid tool call; retrying once")
                response = self._client.chat.completions.create(**kwargs)
        except openai.APIError as exc:
            raise self._translate_error(exc) from exc
        latency_ms = int((time.perf_counter() - started) * 1000)

        if not response.choices:
            raise LLMResponseError("The language model returned no choices.")
        choice = response.choices[0]
        content = (choice.message.content or "").strip()
        tool_calls = tuple(
            ToolCall(id=tc.id, name=tc.function.name, arguments=tc.function.arguments or "{}")
            for tc in (choice.message.tool_calls or [])
            if getattr(tc, "function", None) is not None
        )
        usage = response.usage
        return LLMResult(
            content=content,
            model=response.model or self._model,
            input_tokens=getattr(usage, "prompt_tokens", 0) or 0,
            output_tokens=getattr(usage, "completion_tokens", 0) or 0,
            latency_ms=latency_ms,
            finish_reason=choice.finish_reason,
            tool_calls=tool_calls,
        )

    def _translate_error(self, exc: openai.APIError) -> LLMError:
        # Log the type, status and code only; provider bodies may echo prompt content.
        status = getattr(exc, "status_code", None)
        logger.warning(
            "LLM request failed: %s (status=%s, code=%s, model=%s)", type(exc).__name__, status, exc.code, self._model
        )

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
        if exc.code == INVALID_TOOL_CALL:
            return LLMResponseError("The language model made a mistake while using a tool. Please try again.")
        if isinstance(exc, (openai.BadRequestError, openai.UnprocessableEntityError)):
            return LLMError("The language model rejected the request.")
        return LLMUnavailableError()
