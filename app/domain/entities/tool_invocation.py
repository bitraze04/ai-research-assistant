import uuid

from sqlalchemy import BigInteger, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.entities.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin
from app.domain.enum.llm_call_status import LLMCallStatus


class ToolInvocation(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """Audit record of one tool call made by the model.

    Arguments and results are deliberately not stored: they can contain the
    user's private text. The name, outcome and timing are enough to monitor
    tool behaviour.
    """

    __tablename__ = "tool_invocations"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    session_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("chat_sessions.id", ondelete="SET NULL"), index=True, nullable=True
    )
    # The assistant reply this call contributed to (NULL if the turn failed).
    message_id: Mapped[int | None] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        ForeignKey("messages.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    tool_name: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[LLMCallStatus] = mapped_column(
        Enum(
            LLMCallStatus,
            name="tool_call_status",
            native_enum=False,
            create_constraint=True,
            length=20,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )
    error_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # Order of the call within its turn (timestamps can tie).
    position: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)

    # Read-side names matching the API's ToolCallSummary.
    @property
    def name(self) -> str:
        return self.tool_name

    @property
    def ok(self) -> bool:
        return self.status == LLMCallStatus.SUCCESS
