import uuid
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.entities.base import Base, CreatedAtMixin, TimestampMixin, UUIDPrimaryKeyMixin
from app.domain.enum.message_role import MessageRole

if TYPE_CHECKING:
    from app.domain.entities.citation import MessageCitation
    from app.domain.entities.tool_invocation import ToolInvocation
    from app.domain.entities.user import User


class ChatSession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "chat_sessions"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)

    user: Mapped["User"] = relationship(back_populates="chat_sessions")
    messages: Mapped[list["Message"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Message.id",
    )


class Message(CreatedAtMixin, Base):
    __tablename__ = "messages"

    # Database-generated, monotonically increasing ID: the reliable ordering key
    # for a conversation (timestamps can collide). Access always goes through
    # the owning session, so sequential IDs reveal nothing usable.
    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("chat_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    role: Mapped[MessageRole] = mapped_column(
        Enum(
            MessageRole,
            name="message_role",
            native_enum=False,
            create_constraint=True,
            length=20,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)

    session: Mapped[ChatSession] = relationship(back_populates="messages")
    # Tools the model used to produce this (assistant) message. Loaded in one
    # extra query per batch of messages.
    tool_invocations: Mapped[list["ToolInvocation"]] = relationship(
        order_by="ToolInvocation.position", viewonly=True, lazy="selectin"
    )
    # Document passages this (assistant) message cites as [S1], [S2], ...
    citations: Mapped[list["MessageCitation"]] = relationship(
        order_by="MessageCitation.marker", viewonly=True, lazy="selectin"
    )
