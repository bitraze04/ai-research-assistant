import uuid
from abc import ABC, abstractmethod

from app.domain.entities.chat import ChatSession, Message
from app.domain.entities.citation import MessageCitation


class IChatRepository(ABC):
    """Chat sessions and messages.

    Every session lookup is scoped by `user_id`, so callers cannot accidentally
    load another user's data by guessing an ID.
    """

    @abstractmethod
    def add_session(self, chat_session: ChatSession) -> ChatSession: ...

    @abstractmethod
    def get_session_for_user(self, session_id: uuid.UUID, user_id: uuid.UUID) -> ChatSession | None: ...

    @abstractmethod
    def list_sessions_for_user(self, user_id: uuid.UUID, limit: int, offset: int) -> list[ChatSession]: ...

    @abstractmethod
    def delete_session(self, chat_session: ChatSession) -> None: ...

    @abstractmethod
    def add_message(self, message: Message) -> Message: ...

    @abstractmethod
    def add_citation(self, citation: MessageCitation) -> None: ...

    @abstractmethod
    def list_recent_messages(self, session_id: uuid.UUID, limit: int) -> list[Message]:
        """The newest `limit` messages, returned in chronological order."""

    @abstractmethod
    def search_messages_for_user(
        self, user_id: uuid.UUID, query: str, *, limit: int, exclude_session_id: uuid.UUID | None = None
    ) -> list[tuple[Message, ChatSession]]:
        """Messages containing `query` (case-insensitive) in the user's own sessions, newest first."""

    @abstractmethod
    def list_messages(self, session_id: uuid.UUID, limit: int, offset: int) -> list[Message]: ...
