import uuid

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.domain.entities.citation import MessageCitation
from app.domain.entities.document import Document
from app.domain.enum.document_status import DocumentStatus
from app.domain.interfaces.document_repository import IDocumentRepository
from app.shared.utils.sql import escape_like
from app.shared.utils.time import utcnow


class DocumentRepository(IDocumentRepository):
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

    def get_by_hash(self, user_id: uuid.UUID, sha256: str) -> Document | None:
        return self.db.scalar(select(Document).where(Document.user_id == user_id, Document.sha256 == sha256))

    def existing_ids(self, user_id: uuid.UUID, document_ids: set[uuid.UUID]) -> set[uuid.UUID]:
        if not document_ids:
            return set()
        return set(
            self.db.scalars(select(Document.id).where(Document.user_id == user_id, Document.id.in_(document_ids)))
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
        self.db.execute(
            update(MessageCitation).where(MessageCitation.document_id == document.id).values(snippet="", heading=None)
        )
        self.db.delete(document)
        self.db.flush()

    def reset_to_pending(self, document_id: uuid.UUID) -> bool:
        finished = [DocumentStatus.READY, DocumentStatus.FAILED]
        result = self.db.execute(
            update(Document)
            .where(Document.id == document_id, Document.status.in_(finished))
            .values(status=DocumentStatus.PENDING, error_message=None)
        )
        return result.rowcount > 0

    def claim(self, document_id: uuid.UUID) -> Document | None:
        result = self.db.execute(
            update(Document)
            .where(Document.id == document_id, Document.status == DocumentStatus.PENDING)
            .values(status=DocumentStatus.PROCESSING, updated_at=utcnow())
        )
        return self.db.get(Document, document_id) if result.rowcount else None

    def lock(self, document_id: uuid.UUID) -> Document | None:
        return self.db.scalar(select(Document).where(Document.id == document_id).with_for_update())

    def mark_failed(self, document_id: uuid.UUID, message: str) -> None:
        self.db.execute(
            update(Document)
            .where(Document.id == document_id, Document.status == DocumentStatus.PROCESSING)
            .values(status=DocumentStatus.FAILED, error_message=message[:500], updated_at=utcnow())
        )

    def fail_unfinished(self, message: str) -> int:
        unfinished = [DocumentStatus.PENDING, DocumentStatus.PROCESSING]
        return self.db.execute(
            update(Document)
            .where(Document.status.in_(unfinished), Document.storage_key.is_not(None))
            .values(status=DocumentStatus.FAILED, error_message=message, updated_at=utcnow())
        ).rowcount
