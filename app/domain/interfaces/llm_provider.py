"""Provider-neutral types for calling a language model.

Services depend on `ILLMProvider`, never on a vendor SDK, so providers can be
swapped (or faked in tests) without touching business logic.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Literal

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


class ILLMProvider(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...

    @property
    @abstractmethod
    def model(self) -> str: ...

    @abstractmethod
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
