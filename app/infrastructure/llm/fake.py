"""Deterministic in-memory provider for tests and offline development."""

from collections.abc import Callable
from typing import Literal

from app.domain.exceptions.llm import LLMError
from app.domain.interfaces.llm_provider import ChatMessage, ILLMProvider, LLMResult, ToolCall, ToolSpec

Responder = Callable[[list[ChatMessage], bool], str]
Scripted = str | LLMError | list[ToolCall]


def _echo(messages: list[ChatMessage], json_mode: bool) -> str:
    if json_mode:
        return '{"title": "Test conversation"}'
    last_user = next((m.content for m in reversed(messages) if m.role == "user"), "")
    return f"Echo: {last_user}"


class FakeLLMProvider(ILLMProvider):
    """Records every call. Queue outputs with `script`, otherwise echoes.

    A scripted output is reply text, an LLMError to raise, or a list of
    ToolCalls to request.
    """

    def __init__(self, responder: Responder = _echo, model: str = "fake-model"):
        self._responder = responder
        self._model = model
        self._scripted: list[Scripted] = []
        self.calls: list[dict] = []

    @property
    def name(self) -> str:
        return "fake"

    @property
    def model(self) -> str:
        return self._model

    def script(self, *outputs: Scripted) -> None:
        self._scripted.extend(outputs)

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
        self.calls.append(
            {
                "messages": list(messages),
                "json_mode": json_mode,
                "max_output_tokens": max_output_tokens,
                "tools": [t.name for t in tools] if tools else [],
                "tool_choice": tool_choice,
            }
        )
        tool_calls: tuple[ToolCall, ...] = ()
        if self._scripted:
            output = self._scripted.pop(0)
            if isinstance(output, LLMError):
                raise output
            if isinstance(output, list):
                tool_calls, output = tuple(output), ""
        else:
            output = self._responder(messages, json_mode)
        input_tokens = sum(len(m.content) for m in messages) // 4 + 1
        return LLMResult(
            content=output,
            model=self._model,
            input_tokens=input_tokens,
            output_tokens=len(output) // 4 + 1,
            latency_ms=1,
            finish_reason="tool_calls" if tool_calls else "stop",
            tool_calls=tool_calls,
        )
