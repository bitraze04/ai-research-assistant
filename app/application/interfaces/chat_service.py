import uuid
from abc import ABC, abstractmethod

from app.domain.dtos.chat import ChatSessionCreate, ChatSessionUpdate, MessageCreate
from app.domain.entities.chat import ChatSession, Message
from app.domain.entities.user import User


class IChatService(ABC):
    """Chat sessions and their messages."""

    @abstractmethod
    def create_session(self, user: User, data: ChatSessionCreate) -> ChatSession: ...

    @abstractmethod
    def list_sessions(self, user: User, limit: int, offset: int) -> list[ChatSession]: ...

    @abstractmethod
    def get_session(self, user: User, session_id: uuid.UUID) -> ChatSession: ...

    @abstractmethod
    def rename_session(self, user: User, session_id: uuid.UUID, data: ChatSessionUpdate) -> ChatSession: ...

    @abstractmethod
    def delete_session(self, user: User, session_id: uuid.UUID) -> None: ...

    @abstractmethod
    def add_user_message(self, user: User, session_id: uuid.UUID, data: MessageCreate) -> Message: ...

    @abstractmethod
    def list_messages(self, user: User, session_id: uuid.UUID, limit: int, offset: int) -> list[Message]: ...
