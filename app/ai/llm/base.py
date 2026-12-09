"""Provider-neutral types for calling a language model.

Services depend on `LLMProvider`, never on a vendor SDK, so providers can be
swapped (or faked in tests) without touching business logic.
"""

from dataclasses import dataclass, field
from typing import Any, Literal, Protocol

from app.core.exceptions import AppError

Role = Literal["system", "user", "assistant", "tool"]


@dataclass(frozen=True)
class ToolCall:
    """A model's request to run a tool. `arguments` is the raw JSON string the
    model produced: untrusted until validated by the tool registry."""

    id: str
    name: str
    arguments: str


@dataclass(frozen=True)
class ToolSpec:
    """What the model is told about a tool."""

    name: str
    description: str
    parameters: dict[str, Any]  # JSON Schema for the arguments object


@dataclass(frozen=True)
class ChatMessage:
    role: Role
    content: str
    # Set on assistant messages that request tools.
    tool_calls: tuple[ToolCall, ...] = field(default=())
    # Set on tool messages: which request this result answers.
    tool_call_id: str | None = None


@dataclass(frozen=True)
class LLMResult:
    content: str
    model: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    finish_reason: str | None = None
    tool_calls: tuple[ToolCall, ...] = field(default=())

    @property
    def truncated(self) -> bool:
        return self.finish_reason == "length"


class LLMProvider(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def model(self) -> str: ...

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
        """Return the model's reply, or raise an `LLMError`.

        With `tools` and tool_choice="auto", the model may answer with
        `tool_calls` instead of text. tool_choice="none" keeps the tool
        definitions (needed when history contains tool calls) but forces a
        text answer.
        """
        ...


# Errors. Messages are safe to show to API clients: they never contain
# provider response bodies, prompts, or keys.


class LLMError(AppError):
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
