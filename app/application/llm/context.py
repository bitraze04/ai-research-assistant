"""Fit conversation history into the model's context window."""

from app.domain.interfaces.llm_provider import ChatMessage

# Rough heuristic (~4 characters per token for English). Exact counts depend on
# each model's tokenizer; the budget leaves headroom for that imprecision.
CHARS_PER_TOKEN = 4
PER_MESSAGE_OVERHEAD_TOKENS = 4


def estimate_tokens(text: str) -> int:
    return len(text) // CHARS_PER_TOKEN + PER_MESSAGE_OVERHEAD_TOKENS


def build_context(system_prompt: str, history: list[ChatMessage], token_budget: int) -> list[ChatMessage]:
    """Return [system, *most recent history] within `token_budget`.

    `history` is chronological and ends with the newest user message. Oldest
    messages are dropped first; the newest message is always kept (truncated
    from the front if it alone exceeds the budget), so the model always sees
    the question it is answering.
    """
    if not history:
        raise ValueError("history must contain at least the current user message")

    remaining = token_budget - estimate_tokens(system_prompt)
    newest = history[-1]
    if estimate_tokens(newest.content) > remaining:
        keep_chars = max(remaining - PER_MESSAGE_OVERHEAD_TOKENS, 1) * CHARS_PER_TOKEN
        newest = ChatMessage(newest.role, newest.content[-keep_chars:])
    remaining -= estimate_tokens(newest.content)

    kept: list[ChatMessage] = []
    for message in reversed(history[:-1]):
        cost = estimate_tokens(message.content)
        if cost > remaining:
            break
        kept.append(message)
        remaining -= cost
    kept.reverse()

    # Some providers reject a history that starts with an assistant turn.
    while kept and kept[0].role == "assistant":
        kept.pop(0)

    return [ChatMessage("system", system_prompt), *kept, newest]
