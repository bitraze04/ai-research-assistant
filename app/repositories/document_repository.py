import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.document import Document, DocumentStatus
from app.repositories.utils import escape_like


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

    def search_for_user(
        self,
        user_id: uuid.UUID,
        *,
        filename_contains: str | None = None,
        status: DocumentStatus | None = None,
        limit: int = 20,
    ) -> tuple[list[Document], int]:
        """Matching documents (newest first, up to `limit`) and the total match count."""
        conditions = [Document.user_id == user_id]
        if filename_contains:
            conditions.append(Document.filename.ilike(f"%{escape_like(filename_contains)}%", escape="\\"))
        if status is not None:
            conditions.append(Document.status == status)
        total = self.db.scalar(select(func.count()).select_from(Document).where(*conditions)) or 0
        stmt = select(Document).where(*conditions).order_by(Document.created_at.desc(), Document.id).limit(limit)
        return list(self.db.scalars(stmt)), total

    def delete(self, document: Document) -> None:
        self.db.delete(document)
        self.db.flush()
