"""Get validated, typed output from a model."""

import json
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.domain.exceptions.llm import LLMResponseError
from app.domain.interfaces.llm_provider import ChatMessage, ILLMProvider, LLMResult

T = TypeVar("T", bound=BaseModel)

_FENCE = re.compile(r"^```(?:json)?\s*(.*?)\s*```$", re.DOTALL)


def _parse(text: str, schema: type[T]) -> T:
    text = text.strip()
    if fenced := _FENCE.match(text):  # tolerate ```json ... ``` wrappers
        text = fenced.group(1)
    return schema.model_validate(json.loads(text))


def generate_structured(
    provider: ILLMProvider,
    messages: list[ChatMessage],
    schema: type[T],
    *,
    max_output_tokens: int = 512,
    retries: int = 1,
) -> tuple[T, list[LLMResult]]:
    """Ask for JSON matching `schema`; on invalid output, retry with the error.

    Returns the parsed object and every LLMResult (for usage accounting).
    Raises LLMResponseError if no attempt produced valid output.
    """
    attempts: list[LLMResult] = []
    conversation = list(messages)
    for _ in range(retries + 1):
        result = provider.complete(conversation, max_output_tokens=max_output_tokens, temperature=0, json_mode=True)
        attempts.append(result)
        try:
            return _parse(result.content, schema), attempts
        except (json.JSONDecodeError, ValidationError) as exc:
            error = str(exc).splitlines()[0][:300]
            conversation += [
                ChatMessage("assistant", result.content),
                ChatMessage("user", f"That was not valid. Error: {error}. Reply with corrected JSON only."),
            ]
    raise LLMResponseError("The language model did not return valid structured output.")
