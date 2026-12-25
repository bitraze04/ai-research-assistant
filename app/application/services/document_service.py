import hashlib
import uuid
from pathlib import Path
from typing import BinaryIO

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.application.interfaces.document_service import IDocumentService
from app.application.rag.parsing import detect_content_type
from app.core.Config import get_settings
from app.domain.entities.document import Document
from app.domain.entities.user import User
from app.domain.enum.document_status import DocumentStatus
from app.domain.exceptions.application_exception import ConflictError, NotFoundError
from app.domain.exceptions.documents import (
    DocumentParseError,
    DocumentTooLargeError,
    DuplicateDocumentError,
    InvalidDocumentError,
    UnsupportedDocumentError,
)
from app.domain.interfaces.document_repository import IDocumentRepository
from app.domain.interfaces.file_storage import IFileStorage


class DocumentService(IDocumentService):
    """Upload and manage documents. Indexing happens in IngestionService."""

    def __init__(self, db: Session, storage: IFileStorage, documents: IDocumentRepository):
        self.db = db
        self.storage = storage
        self.repo = documents

    def upload(self, user: User, file: BinaryIO, filename: str | None) -> Document:
        """Check and store a file. The caller queues the returned document."""
        name = _safe_filename(filename)
        size, sha256 = _measure(file, get_settings().max_document_size_bytes)
        try:
            content_type = detect_content_type(file, name)
        except DocumentParseError as exc:
            raise UnsupportedDocumentError(str(exc)) from exc
        self._reject_duplicate(user.id, sha256)

        user_id = user.id
        key = self.storage.new_key(user_id)
        file.seek(0)
        self.storage.save(key, file)
        try:
            document = self.repo.add(
                Document(
                    user_id=user_id,
                    filename=name,
                    content_type=content_type,
                    file_size=size,
                    sha256=sha256,
                    storage_key=key,
                    status=DocumentStatus.PENDING,
                )
            )
            self.db.commit()
        except Exception as exc:
            self.db.rollback()
            self.storage.delete(key)
            if isinstance(exc, IntegrityError):  # the same file, uploaded twice at once
                self._reject_duplicate(user_id, sha256)
            raise
        return document

    def _reject_duplicate(self, user_id: uuid.UUID, sha256: str) -> None:
        existing = self.repo.get_by_hash(user_id, sha256)
        if existing is not None:
            raise DuplicateDocumentError(f'You already uploaded this file as "{existing.filename}".')

    def list(self, user: User, limit: int, offset: int) -> list[Document]:
        return self.repo.list_for_user(user.id, limit, offset)

    def get(self, user: User, document_id: uuid.UUID) -> Document:
        document = self.repo.get_for_user(document_id, user.id)
        if document is None:
            raise NotFoundError("Document not found.")
        return document

    def file_path(self, user: User, document_id: uuid.UUID) -> tuple[Document, Path]:
        document = self.get(user, document_id)
        path = self.storage.path(document.storage_key) if document.storage_key else None
        if path is None or not path.is_file():
            raise NotFoundError("This document has no stored file.")
        return document, path

    def reprocess(self, user: User, document_id: uuid.UUID) -> Document:
        """Reset a finished document to pending. The caller queues it."""
        document, _ = self.file_path(user, document_id)
        reset = self.repo.reset_to_pending(document.id)
        self.db.commit()
        if not reset:
            raise ConflictError("This document is already being processed.")
        self.db.refresh(document)
        return document

    def delete(self, user: User, document_id: uuid.UUID) -> None:
        """Delete the document, its file, its passages, and the copies of its
        text kept with citations."""
        document = self.get(user, document_id)
        key = document.storage_key
        self.repo.delete(document)
        self.db.commit()
        if key:
            self.storage.delete(key)


def _safe_filename(filename: str | None) -> str:
    """Display name only: files are stored under generated keys."""
    name = (filename or "").replace("\\", "/").rsplit("/", 1)[-1]
    name = "".join(ch for ch in name if ch.isprintable()).strip()
    if not name or name in {".", ".."}:
        raise InvalidDocumentError("The file needs a name.")
    if len(name) > 255:
        raise InvalidDocumentError("The filename is too long (255 characters at most).")
    return name


def _measure(file: BinaryIO, max_size: int) -> tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    file.seek(0)
    while block := file.read(1024 * 1024):
        size += len(block)
        if size > max_size:
            raise DocumentTooLargeError(f"The file is larger than the {max_size // (1024 * 1024)} MB limit.")
        digest.update(block)
    if size == 0:
        raise InvalidDocumentError("The file is empty.")
    return size, digest.hexdigest()
