import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.entities.chat import ChatSession, Message
from app.domain.entities.citation import MessageCitation
from app.domain.interfaces.chat_repository import IChatRepository
from app.shared.utils.sql import escape_like


class ChatRepository(IChatRepository):
    def __init__(self, db: Session):
        self.db = db

    def add_session(self, chat_session: ChatSession) -> ChatSession:
        self.db.add(chat_session)
        self.db.flush()
        return chat_session

    def get_session_for_user(self, session_id: uuid.UUID, user_id: uuid.UUID) -> ChatSession | None:
        return self.db.scalar(
            select(ChatSession).where(ChatSession.id == session_id, ChatSession.user_id == user_id)
        )

    def list_sessions_for_user(self, user_id: uuid.UUID, limit: int, offset: int) -> list[ChatSession]:
        stmt = (
            select(ChatSession)
            .where(ChatSession.user_id == user_id)
            .order_by(ChatSession.updated_at.desc(), ChatSession.id)
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt))

    def delete_session(self, chat_session: ChatSession) -> None:
        self.db.delete(chat_session)
        self.db.flush()

    def add_message(self, message: Message) -> Message:
        self.db.add(message)
        self.db.flush()
        return message

    def add_citation(self, citation: MessageCitation) -> None:
        self.db.add(citation)
        self.db.flush()

    def list_recent_messages(self, session_id: uuid.UUID, limit: int) -> list[Message]:
        """The newest `limit` messages, returned in chronological order."""
        stmt = select(Message).where(Message.session_id == session_id).order_by(Message.id.desc()).limit(limit)
        return list(reversed(list(self.db.scalars(stmt))))

    def search_messages_for_user(
        self, user_id: uuid.UUID, query: str, *, limit: int, exclude_session_id: uuid.UUID | None = None
    ) -> list[tuple[Message, ChatSession]]:
        """Messages containing `query` (case-insensitive) in the user's own sessions, newest first."""
        conditions = [
            ChatSession.user_id == user_id,
            Message.content.ilike(f"%{escape_like(query)}%", escape="\\"),
        ]
        if exclude_session_id is not None:
            conditions.append(ChatSession.id != exclude_session_id)
        stmt = (
            select(Message, ChatSession)
            .join(ChatSession, Message.session_id == ChatSession.id)
            .where(*conditions)
            .order_by(Message.id.desc())
            .limit(limit)
        )
        return [(m, s) for m, s in self.db.execute(stmt)]

    def list_messages(self, session_id: uuid.UUID, limit: int, offset: int) -> list[Message]:
        stmt = (
            select(Message)
            .where(Message.session_id == session_id)
            .order_by(Message.id)
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt))
