import uuid
from abc import ABC, abstractmethod

from app.domain.dtos.chat import AskResponse, MessageCreate
from app.domain.entities.user import User


class IAssistantService(ABC):
    """Answers questions within a chat session."""

    @abstractmethod
    def ask(self, user: User, session_id: uuid.UUID, data: MessageCreate) -> AskResponse: ...
