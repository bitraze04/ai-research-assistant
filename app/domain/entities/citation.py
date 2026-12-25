import uuid

from sqlalchemy import BigInteger, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.entities.base import Base, UUIDPrimaryKeyMixin


class MessageCitation(UUIDPrimaryKeyMixin, Base):
    """A passage an assistant message cites. Marker 1 is written `[S1]`.

    The passage is copied, so a citation still shows what the answer was based
    on after the document is re-indexed. When the document is deleted the copy
    is erased (see DocumentService.delete) and only the filename remains.
    """

    __tablename__ = "message_citations"
    __table_args__ = (UniqueConstraint("message_id", "marker"),)

    message_id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        ForeignKey("messages.id", ondelete="CASCADE"),
        nullable=False,
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("documents.id", ondelete="SET NULL"), index=True, nullable=True
    )
    marker: Mapped[int] = mapped_column(Integer, nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    heading: Mapped[str | None] = mapped_column(String(300), nullable=True)
    page_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    page_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    snippet: Mapped[str] = mapped_column(Text, nullable=False)
