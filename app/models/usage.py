import enum
import uuid

from sqlalchemy import BigInteger, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin


class LLMCallStatus(str, enum.Enum):
    SUCCESS = "success"
    ERROR = "error"


class LLMUsage(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    """One row per model call: tokens, latency, cost and outcome.

    Kept when a chat session is deleted (session_id becomes NULL) so cost
    history stays complete; removed with the user.
    """

    __tablename__ = "llm_usage"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    session_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("chat_sessions.id", ondelete="SET NULL"), index=True, nullable=True
    )
    purpose: Mapped[str] = mapped_column(String(50), nullable=False)
    provider: Mapped[str] = mapped_column(String(100), nullable=False)
    model: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[LLMCallStatus] = mapped_column(
        Enum(
            LLMCallStatus,
            name="llm_call_status",
            native_enum=False,
            create_constraint=True,
            length=20,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )
    error_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # Millionths of a US dollar: exact integer arithmetic on every database.
    cost_micro_usd: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
