import uuid
from abc import ABC, abstractmethod

from app.domain.entities.document import Document
from app.domain.enum.document_status import DocumentStatus


class IDocumentRepository(ABC):
    """Documents and their processing status."""

    @abstractmethod
    def add(self, document: Document) -> Document: ...

    @abstractmethod
    def get_for_user(self, document_id: uuid.UUID, user_id: uuid.UUID) -> Document | None: ...

    @abstractmethod
    def get_by_hash(self, user_id: uuid.UUID, sha256: str) -> Document | None: ...

    @abstractmethod
    def existing_ids(self, user_id: uuid.UUID, document_ids: set[uuid.UUID]) -> set[uuid.UUID]: ...

    @abstractmethod
    def list_for_user(self, user_id: uuid.UUID, limit: int, offset: int) -> list[Document]: ...

    @abstractmethod
    def search_for_user(
        self,
        user_id: uuid.UUID,
        *,
        filename_contains: str | None = None,
        status: DocumentStatus | None = None,
        limit: int = 20,
    ) -> tuple[list[Document], int]:
        """Matching documents (newest first, up to `limit`) and the total match count."""

    @abstractmethod
    def delete(self, document: Document) -> None:
        """Delete a document and the copies of its text kept with citations."""

    @abstractmethod
    def reset_to_pending(self, document_id: uuid.UUID) -> bool:
        """Make a finished document pending again. False if it isn't finished."""

    @abstractmethod
    def claim(self, document_id: uuid.UUID) -> Document | None:
        """Move a pending document to processing. None if it isn't pending, so a
        document is processed once even if queued twice."""

    @abstractmethod
    def lock(self, document_id: uuid.UUID) -> Document | None:
        """Load a document and keep others from changing it until commit."""

    @abstractmethod
    def mark_failed(self, document_id: uuid.UUID, message: str) -> None:
        """Record why a document that was being processed failed."""

    @abstractmethod
    def fail_unfinished(self, message: str) -> int:
        """Mark every pending or processing upload as failed; returns how many."""
