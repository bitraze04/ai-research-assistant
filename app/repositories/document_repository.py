import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document


class DocumentRepository:
    """Persistence for document metadata, always scoped by owner."""

    def __init__(self, db: Session):
        self.db = db

    def add(self, document: Document) -> Document:
        self.db.add(document)
        self.db.flush()
        return document

    def get_for_user(self, document_id: uuid.UUID, user_id: uuid.UUID) -> Document | None:
        return self.db.scalar(
            select(Document).where(Document.id == document_id, Document.user_id == user_id)
        )

    def list_for_user(self, user_id: uuid.UUID, limit: int, offset: int) -> list[Document]:
        stmt = (
            select(Document)
            .where(Document.user_id == user_id)
            .order_by(Document.created_at.desc(), Document.id)
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt))

    def delete(self, document: Document) -> None:
        self.db.delete(document)
        self.db.flush()
