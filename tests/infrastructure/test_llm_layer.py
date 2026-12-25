"""Unit tests for the AI layer: context building, structured output, and the
OpenAI-compatible provider against a mocked HTTP transport (no network)."""

import json

import httpx
import pytest
from pydantic import BaseModel

from app.application.llm.context import build_context, estimate_tokens
from app.application.llm.structured import generate_structured
from app.domain.exceptions.llm import (
    LLMConfigurationError,
    LLMError,
    LLMRateLimitError,
    LLMResponseError,
    LLMUnavailableError,
)
from app.domain.interfaces.llm_provider import ChatMessage
from app.infrastructure.llm.fake import FakeLLMProvider
from app.infrastructure.llm.openai_compatible import OpenAICompatibleProvider

# --- context -----------------------------------------------------------------


def msgs(*pairs):
    return [ChatMessage(role, content) for role, content in pairs]


def test_context_keeps_everything_when_it_fits():
    history = msgs(("user", "a"), ("assistant", "b"), ("user", "c"))
    out = build_context("sys", history, token_budget=1000)
    assert [(m.role, m.content) for m in out] == [("system", "sys"), ("user", "a"), ("assistant", "b"), ("user", "c")]


def test_context_drops_oldest_first_and_keeps_newest():
    big = "x" * 400  # ~104 tokens each
    history = msgs(("user", big), ("assistant", big), ("user", big), ("assistant", big), ("user", "latest"))
    budget = estimate_tokens("sys") + estimate_tokens("latest") + 2 * estimate_tokens(big)
    out = build_context("sys", history, token_budget=budget)
    assert out[0].role == "system" and out[-1].content == "latest"
    # Kept the two most recent older messages, then dropped a leading assistant turn.
    assert [m.role for m in out] == ["system", "user", "assistant", "user"]


def test_context_never_starts_history_with_assistant():
    big = "x" * 400
    history = msgs(("user", big), ("assistant", "short"), ("user", "latest"))
    budget = estimate_tokens("sys") + estimate_tokens("latest") + estimate_tokens("short")
    out = build_context("sys", history, token_budget=budget)
    assert [m.role for m in out] == ["system", "user"]


def test_context_truncates_oversized_newest_message_from_the_front():
    history = msgs(("user", "A" * 1000 + "END"))
    out = build_context("sys", history, token_budget=50)
    assert out[-1].content.endswith("END")
    assert sum(estimate_tokens(m.content) for m in out) <= 50 + 4


def test_context_requires_a_message():
    with pytest.raises(ValueError):
        build_context("sys", [], 100)


# --- structured output -------------------------------------------------------


class Answer(BaseModel):
    value: int


def test_structured_success_first_try():
    provider = FakeLLMProvider(responder=lambda m, j: '{"value": 42}')
    parsed, attempts = generate_structured(provider, msgs(("user", "?")), Answer)
    assert parsed.value == 42 and len(attempts) == 1
    assert provider.calls[0]["json_mode"] is True


def test_structured_retry_sends_error_back():
    provider = FakeLLMProvider()
    provider.script('{"value": "not a number"}', '{"value": 7}')
    parsed, attempts = generate_structured(provider, msgs(("user", "?")), Answer)
    assert parsed.value == 7 and len(attempts) == 2
    retry_messages = provider.calls[1]["messages"]
    assert retry_messages[-1].role == "user" and "not valid" in retry_messages[-1].content


def test_structured_gives_up_after_retries():
    provider = FakeLLMProvider(responder=lambda m, j: "nope")
    with pytest.raises(LLMResponseError):
        generate_structured(provider, msgs(("user", "?")), Answer, retries=1)
    assert len(provider.calls) == 2


# --- OpenAI-compatible provider over a mocked transport ----------------------


def make_provider(handler, **kwargs) -> OpenAICompatibleProvider:
    return OpenAICompatibleProvider(
        api_key="test-key",
        base_url="https://api.groq.com/openai/v1",
        model="test/model",
        max_retries=0,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        **kwargs,
    )


def completion(content="Hi there", finish_reason="stop"):
    return {
        "id": "c1", "object": "chat.completion", "created": 0, "model": "test/model",
        "choices": [{"index": 0, "finish_reason": finish_reason,
                     "message": {"role": "assistant", "content": content}}],
        "usage": {"prompt_tokens": 11, "completion_tokens": 3, "total_tokens": 14},
    }


def test_provider_success_parses_reply_and_usage():
    seen = {}

    def handler(request: httpx.Request):
        seen["auth"] = request.headers["authorization"]
        seen["url"] = str(request.url)
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json=completion())

    provider = make_provider(handler, default_temperature=0.5, default_max_output_tokens=99)
    result = provider.complete(msgs(("system", "s"), ("user", "u")))
    assert (result.content, result.input_tokens, result.output_tokens) == ("Hi there", 11, 3)
    assert result.truncated is False
    assert seen["auth"] == "Bearer test-key"
    assert seen["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert seen["body"]["messages"] == [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]
    assert seen["body"]["temperature"] == 0.5 and seen["body"]["max_tokens"] == 99
    assert "response_format" not in seen["body"]
    assert provider.name == "groq.com"


def test_provider_json_mode_and_truncation():
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json=completion('{"a": 1}', finish_reason="length"))

    result = make_provider(handler).complete(msgs(("user", "u")), json_mode=True)
    assert bodies[0]["response_format"] == {"type": "json_object"}
    assert result.truncated is True


@pytest.mark.parametrize(
    "status,expected",
    [
        (401, LLMConfigurationError),
        (403, LLMConfigurationError),
        (404, LLMConfigurationError),
        (429, LLMRateLimitError),
        (500, LLMUnavailableError),
        (503, LLMUnavailableError),
        (400, LLMError),
    ],
)
def test_provider_http_errors_are_translated(status, expected):
    provider = make_provider(lambda r: httpx.Response(status, json={"error": {"message": "secret prompt echo"}}))
    with pytest.raises(expected) as info:
        provider.complete(msgs(("user", "u")))
    assert "secret prompt echo" not in info.value.message  # provider bodies never reach clients


def test_provider_retries_an_invalid_tool_call_once():
    failure = httpx.Response(400, json={"error": {"message": "bad call", "code": "tool_use_failed"}})
    replies = [failure, httpx.Response(200, json=completion())]
    assert make_provider(lambda r: replies.pop(0)).complete(msgs(("user", "u"))).content == "Hi there"

    calls = []

    def always_fails(request):
        calls.append(request)
        return httpx.Response(400, json={"error": {"message": "bad call", "code": "tool_use_failed"}})

    with pytest.raises(LLMResponseError):
        make_provider(always_fails).complete(msgs(("user", "u")))
    assert len(calls) == 2


def test_provider_rate_limit_passes_retry_after():
    provider = make_provider(lambda r: httpx.Response(429, headers={"retry-after": "12"}, json={}))
    with pytest.raises(LLMRateLimitError) as info:
        provider.complete(msgs(("user", "u")))
    assert info.value.headers == {"Retry-After": "12"}


def test_provider_network_failure_is_unavailable():
    def handler(request):
        raise httpx.ConnectError("boom", request=request)

    with pytest.raises(LLMUnavailableError):
        make_provider(handler).complete(msgs(("user", "u")))


def test_provider_requires_api_key():
    with pytest.raises(LLMConfigurationError):
        OpenAICompatibleProvider(api_key="", base_url="https://x", model="m")
