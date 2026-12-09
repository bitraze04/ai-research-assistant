"""Generate assistant replies for chat sessions."""

import logging
import uuid

from sqlalchemy.orm import Session

from app.ai.context import build_context
from app.ai.llm.base import ChatMessage, LLMError, LLMProvider, LLMResponseError
from app.ai.prompts import CHAT_SYSTEM_PROMPT, TITLE_SYSTEM_PROMPT
from app.ai.structured import generate_structured
from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.db.base import utcnow
from app.models.chat import ChatSession, Message, MessageRole
from app.models.user import User
from app.repositories.chat_repository import ChatRepository
from app.schemas.chat import DEFAULT_SESSION_TITLE, AskResponse, CallUsage, GeneratedTitle, MessageCreate, MessageRead
from app.services.usage_service import UsageService

logger = logging.getLogger(__name__)

# Upper bound on rows loaded per request; the token budget trims further.
MAX_HISTORY_MESSAGES = 100
TITLE_INPUT_CHARS = 1000


class AssistantService:
    def __init__(self, db: Session, provider: LLMProvider):
        self.db = db
        self.provider = provider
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

        try:
            result = self.provider.complete(context)
        except LLMError as exc:
            self.usage.record_failure(
                user_id=user.id, session_id=session_id, purpose="chat_reply", provider=self.provider, error=exc
            )
            raise
        if not result.content:
            # e.g. a reasoning model spent its whole output budget thinking.
            error = LLMResponseError("The language model returned an empty reply. Please try again.")
            self.usage.record_failure(
                user_id=user.id, session_id=session_id, purpose="chat_reply", provider=self.provider, error=error,
                result=result,
            )
            raise error

        # The session may have been deleted while the model was answering.
        chat_session = self.chat.get_session_for_user(session_id, user.id)
        self.usage.record_success(
            user_id=user.id,
            session_id=chat_session.id if chat_session else None,
            purpose="chat_reply",
            provider=self.provider,
            result=result,
        )
        if chat_session is None:
            self.db.commit()
            raise NotFoundError("Chat session not found.")

        user_message = self.chat.add_message(
            Message(session_id=chat_session.id, role=MessageRole.USER, content=data.content)
        )
        assistant_message = self.chat.add_message(
            Message(session_id=chat_session.id, role=MessageRole.ASSISTANT, content=result.content)
        )
        chat_session.updated_at = utcnow()
        self.db.commit()

        if is_first_exchange:
            self._generate_title(user, chat_session, data.content, result.content)

        return AskResponse(
            user_message=MessageRead.model_validate(user_message),
            assistant_message=MessageRead.model_validate(assistant_message),
            session_title=chat_session.title,
            truncated=result.truncated,
            usage=CallUsage(
                model=result.model,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                latency_ms=result.latency_ms,
            ),
        )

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
