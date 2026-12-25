import uuid

from sqlalchemy.orm import Session

from app.application.interfaces.chat_service import IChatService
from app.domain.dtos.chat import ChatSessionCreate, ChatSessionUpdate, MessageCreate
from app.domain.entities.chat import ChatSession, Message
from app.domain.entities.user import User
from app.domain.enum.message_role import MessageRole
from app.domain.exceptions.application_exception import NotFoundError
from app.domain.interfaces.chat_repository import IChatRepository
from app.shared.utils.time import utcnow


class ChatService(IChatService):
    """Chat use cases. Deletion policy: deleting a session hard-deletes its messages."""

    def __init__(self, db: Session, chats: IChatRepository):
        self.db = db
        self.repo = chats

    def create_session(self, user: User, data: ChatSessionCreate) -> ChatSession:
        chat_session = self.repo.add_session(ChatSession(user_id=user.id, title=data.title))
        self.db.commit()
        return chat_session

    def list_sessions(self, user: User, limit: int, offset: int) -> list[ChatSession]:
        return self.repo.list_sessions_for_user(user.id, limit, offset)

    def get_session(self, user: User, session_id: uuid.UUID) -> ChatSession:
        # Another user's session is reported as "not found" so IDs leak nothing.
        chat_session = self.repo.get_session_for_user(session_id, user.id)
        if chat_session is None:
            raise NotFoundError("Chat session not found.")
        return chat_session

    def rename_session(self, user: User, session_id: uuid.UUID, data: ChatSessionUpdate) -> ChatSession:
        chat_session = self.get_session(user, session_id)
        if chat_session.title != data.title:
            chat_session.title = data.title  # updated_at bumps via onupdate
            self.db.commit()
        return chat_session

    def delete_session(self, user: User, session_id: uuid.UUID) -> None:
        chat_session = self.get_session(user, session_id)
        self.repo.delete_session(chat_session)
        self.db.commit()

    def add_user_message(self, user: User, session_id: uuid.UUID, data: MessageCreate) -> Message:
        chat_session = self.get_session(user, session_id)
        message = self.repo.add_message(
            Message(session_id=chat_session.id, role=MessageRole.USER, content=data.content)
        )
        chat_session.updated_at = utcnow()  # surface recently active sessions first
        self.db.commit()
        return message

    def list_messages(self, user: User, session_id: uuid.UUID, limit: int, offset: int) -> list[Message]:
        chat_session = self.get_session(user, session_id)
        return self.repo.list_messages(chat_session.id, limit, offset)
