"""Generate assistant replies for chat sessions, with optional tool use."""

import logging
import uuid
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.ai.context import build_context
from app.ai.llm.base import ChatMessage, LLMError, LLMProvider, LLMResponseError, LLMResult
from app.ai.prompts import CHAT_SYSTEM_PROMPT, TITLE_SYSTEM_PROMPT
from app.ai.structured import generate_structured
from app.ai.tools.base import ToolContext, ToolOutcome
from app.ai.tools.registry import ToolRegistry
from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.db.base import utcnow
from app.models.chat import ChatSession, Message, MessageRole
from app.models.user import User
from app.repositories.chat_repository import ChatRepository
from app.schemas.chat import (
    DEFAULT_SESSION_TITLE,
    AskResponse,
    CallUsage,
    GeneratedTitle,
    MessageCreate,
    MessageRead,
    ToolCallSummary,
)
from app.services.usage_service import UsageService

logger = logging.getLogger(__name__)

# Upper bound on rows loaded per request; the token budget trims further.
MAX_HISTORY_MESSAGES = 100
TITLE_INPUT_CHARS = 1000


@dataclass
class _Turn:
    """Everything that happened while producing one reply."""

    results: list[LLMResult] = field(default_factory=list)
    outcomes: list[ToolOutcome] = field(default_factory=list)

    @property
    def final(self) -> LLMResult:
        return self.results[-1]


class AssistantService:
    def __init__(self, db: Session, provider: LLMProvider, tools: ToolRegistry | None = None):
        self.db = db
        self.provider = provider
        self.tools = tools
        self.chat = ChatRepository(db)
        self.usage = UsageService(db)

    def ask(self, user: User, session_id: uuid.UUID, data: MessageCreate) -> AskResponse:
        """Answer a user message within a session.

        The user message and the reply are saved together only after the model
        succeeds, so a failed call leaves the conversation unchanged and the
        client can simply retry.
        """
        chat_session = self._get_session(user, session_id)
        rows = self.chat.list_recent_messages(chat_session.id, MAX_HISTORY_MESSAGES)
        is_first_exchange = not rows and chat_session.title == DEFAULT_SESSION_TITLE

        history = [
            ChatMessage(m.role.value, m.content) for m in rows if m.role in (MessageRole.USER, MessageRole.ASSISTANT)
        ]
        history.append(ChatMessage("user", data.content))
        context = build_context(CHAT_SYSTEM_PROMPT, history, get_settings().llm_context_token_budget)

        # End the read transaction so no DB connection is held during the
        # (potentially slow) model call.
        self.db.commit()

        turn = self._run_turn(user, session_id, context)

        # The session may have been deleted while the model was answering.
        chat_session = self.chat.get_session_for_user(session_id, user.id)
        if chat_session is None:
            self._record_turn(user, None, None, turn)
            self.db.commit()
            raise NotFoundError("Chat session not found.")

        user_message = self.chat.add_message(
            Message(session_id=chat_session.id, role=MessageRole.USER, content=data.content)
        )
        assistant_message = self.chat.add_message(
            Message(session_id=chat_session.id, role=MessageRole.ASSISTANT, content=turn.final.content)
        )
        self._record_turn(user, chat_session.id, assistant_message.id, turn)
        chat_session.updated_at = utcnow()
        self.db.commit()

        if is_first_exchange:
            self._generate_title(user, chat_session, data.content, turn.final.content)

        return AskResponse(
            user_message=MessageRead.model_validate(user_message),
            assistant_message=MessageRead.model_validate(assistant_message),
            session_title=chat_session.title,
            truncated=turn.final.truncated,
            tool_calls=[
                ToolCallSummary(name=o.name, ok=o.ok, error_code=o.error_code, latency_ms=o.latency_ms)
                for o in turn.outcomes
            ],
            usage=CallUsage(
                model=turn.final.model,
                llm_calls=len(turn.results),
                input_tokens=sum(r.input_tokens for r in turn.results),
                output_tokens=sum(r.output_tokens for r in turn.results),
                latency_ms=sum(r.latency_ms for r in turn.results),
            ),
        )

    # -- the tool loop ---------------------------------------------------------

    def _run_turn(self, user: User, session_id: uuid.UUID, context: list[ChatMessage]) -> _Turn:
        """Call the model, running requested tools, until it gives a text answer.

        Each round the model may request tools; their results are appended and
        the model is called again. After `llm_max_tool_rounds` rounds the model
        is forced to answer (tool_choice="none"), so a turn always ends.
        """
        settings = get_settings()
        specs = self.tools.specs() if self.tools else None
        messages = list(context)
        turn = _Turn()
        rounds = 0

        while True:
            tools_allowed = bool(specs) and rounds < settings.llm_max_tool_rounds
            try:
                result = self.provider.complete(
                    messages, tools=specs, tool_choice="auto" if tools_allowed else "none"
                )
            except LLMError as exc:
                self._record_failed_turn(user, session_id, turn, exc)
                raise
            turn.results.append(result)

            if result.tool_calls and tools_allowed:
                rounds += 1
                messages.append(ChatMessage("assistant", result.content, tool_calls=result.tool_calls))
                messages.extend(self._run_tools(user, session_id, result, turn, settings.llm_max_tool_calls_per_round))
                continue

            if not result.content:
                # e.g. a reasoning model spent its whole output budget thinking,
                # or it requested tools after being told not to.
                error = LLMResponseError("The language model returned an empty reply. Please try again.")
                turn.results.pop()
                self._record_failed_turn(user, session_id, turn, error, failed_result=result)
                raise error
            return turn

    def _run_tools(
        self, user: User, session_id: uuid.UUID, result: LLMResult, turn: _Turn, max_calls: int
    ) -> list[ChatMessage]:
        ctx = ToolContext(db=self.db, user=user, session_id=session_id)
        replies: list[ChatMessage] = []
        round_outcomes: list[ToolOutcome] = []
        for index, call in enumerate(result.tool_calls):
            if index >= max_calls:
                outcome = self.tools.reject(
                    call, "too_many_tool_calls", f"Only {max_calls} tool calls are allowed per step."
                )
            else:
                outcome = self.tools.execute(call, ctx)
            round_outcomes.append(outcome)
            replies.append(ChatMessage("tool", outcome.content, tool_call_id=call.id))
        turn.outcomes.extend(round_outcomes)
        # Tools are read-only: end their transaction so no connection is held
        # during the next model call (and discard it if a tool failed midway).
        if any(o.error_code == "tool_failed" for o in round_outcomes):
            self.db.rollback()
        else:
            self.db.commit()
        return replies

    # -- accounting --------------------------------------------------------------

    def _record_turn(self, user: User, session_id: uuid.UUID | None, message_id: int | None, turn: _Turn) -> None:
        for result in turn.results:
            self.usage.record_success(
                user_id=user.id, session_id=session_id, purpose="chat_reply", provider=self.provider, result=result
            )
        self.usage.record_tool_outcomes(
            user_id=user.id, session_id=session_id, message_id=message_id, outcomes=turn.outcomes
        )

    def _record_failed_turn(
        self, user: User, session_id: uuid.UUID, turn: _Turn, error: LLMError, failed_result: LLMResult | None = None
    ) -> None:
        """Record the calls that did happen plus the failure, in one transaction."""
        try:
            self._record_turn(user, session_id, None, turn)
        except Exception:
            self.db.rollback()
            logger.exception("Failed to record usage for a failed turn")
        self.usage.record_failure(
            user_id=user.id, session_id=session_id, purpose="chat_reply", provider=self.provider, error=error,
            result=failed_result,
        )

    # -- helpers -----------------------------------------------------------------

    def _get_session(self, user: User, session_id: uuid.UUID) -> ChatSession:
        chat_session = self.chat.get_session_for_user(session_id, user.id)
        if chat_session is None:
            raise NotFoundError("Chat session not found.")
        return chat_session

    def _generate_title(self, user: User, chat_session: ChatSession, question: str, answer: str) -> None:
        """Best effort: name the session from its first exchange. Never raises."""
        excerpt = (
            f"User: {question[:TITLE_INPUT_CHARS]}\n\n"
            f"Assistant: {answer[:TITLE_INPUT_CHARS]}"
        )
        messages = [ChatMessage("system", TITLE_SYSTEM_PROMPT), ChatMessage("user", excerpt)]
        try:
            title, attempts = generate_structured(self.provider, messages, GeneratedTitle)
        except LLMError as exc:
            logger.info("Session title generation failed: %s", exc.code)
            self.usage.record_failure(
                user_id=user.id, session_id=chat_session.id, purpose="session_title", provider=self.provider, error=exc
            )
            return
        for attempt in attempts:
            self.usage.record_success(
                user_id=user.id, session_id=chat_session.id, purpose="session_title", provider=self.provider,
                result=attempt,
            )
        chat_session.title = title.title[:255]
        self.db.commit()
