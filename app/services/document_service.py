import uuid

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError, NotFoundError
from app.models.document import Document, DocumentStatus
from app.models.user import User
from app.repositories.document_repository import DocumentRepository
from app.schemas.document import DocumentCreate


class DocumentTooLargeError(AppError):
    status_code = 413
    code = "document_too_large"
    message = "Document exceeds the maximum allowed size."


class DocumentService:
    """Document metadata use cases. File storage and processing arrive in a later phase."""

    def __init__(self, db: Session):
        self.db = db
        self.repo = DocumentRepository(db)

    def create(self, user: User, data: DocumentCreate) -> Document:
        max_size = get_settings().max_document_size_bytes
        if data.file_size > max_size:
            raise DocumentTooLargeError(f"Document exceeds the maximum allowed size of {max_size} bytes.")
        document = self.repo.add(
            Document(
                user_id=user.id,
                filename=data.filename,
                content_type=data.content_type,
                file_size=data.file_size,
                status=DocumentStatus.PENDING,
            )
        )
        self.db.commit()
        return document

    def list(self, user: User, limit: int, offset: int) -> list[Document]:
        return self.repo.list_for_user(user.id, limit, offset)

    def get(self, user: User, document_id: uuid.UUID) -> Document:
        document = self.repo.get_for_user(document_id, user.id)
        if document is None:
            raise NotFoundError("Document not found.")
        return document

    def delete(self, user: User, document_id: uuid.UUID) -> None:
        document = self.get(user, document_id)
        self.repo.delete(document)
        self.db.commit()
