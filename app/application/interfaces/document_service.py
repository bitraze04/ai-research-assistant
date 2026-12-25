import uuid
from abc import ABC, abstractmethod
from pathlib import Path
from typing import BinaryIO

from app.domain.entities.document import Document
from app.domain.entities.user import User


class IDocumentService(ABC):
    """Upload and manage documents."""

    @abstractmethod
    def upload(self, user: User, file: BinaryIO, filename: str | None) -> Document: ...

    @abstractmethod
    def list(self, user: User, limit: int, offset: int) -> list[Document]: ...

    @abstractmethod
    def get(self, user: User, document_id: uuid.UUID) -> Document: ...

    @abstractmethod
    def file_path(self, user: User, document_id: uuid.UUID) -> tuple[Document, Path]: ...

    @abstractmethod
    def reprocess(self, user: User, document_id: uuid.UUID) -> Document: ...

    @abstractmethod
    def delete(self, user: User, document_id: uuid.UUID) -> None: ...
