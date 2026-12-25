"""Turn uploaded files into searchable passages, in the background."""

import logging
import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from sqlalchemy.orm import Session, sessionmaker

from app.application.interfaces.ingestion_service import IIngestionQueue, IIngestionService
from app.application.rag.chunking import Chunk, chunk_blocks
from app.application.rag.parsing import parse_document
from app.core.Config import get_settings
from app.domain.entities.document_chunk import DocumentChunk
from app.domain.enum.document_status import DocumentStatus
from app.domain.exceptions.documents import DocumentParseError, EmbeddingError
from app.domain.interfaces.chunk_repository import IChunkRepository
from app.domain.interfaces.document_repository import IDocumentRepository
from app.domain.interfaces.embedding_provider import IEmbeddingProvider
from app.domain.interfaces.file_storage import IFileStorage
from app.shared.utils.time import utcnow

logger = logging.getLogger(__name__)

INTERRUPTED_MESSAGE = "Processing was interrupted by a restart. Please try again."


class IngestionService(IIngestionService):
    """Runs outside any request, so it opens its own database sessions and
    builds the repositories for each one."""

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        storage: IFileStorage,
        embedder: IEmbeddingProvider,
        documents: Callable[[Session], IDocumentRepository],
        chunks: Callable[[Session], IChunkRepository],
    ):
        self._session_factory = session_factory
        self._storage = storage
        self._embedder = embedder
        self._documents = documents
        self._chunks = chunks

    def process(self, document_id: uuid.UUID) -> None:
        """Index one pending document. Never raises: failures are recorded on it."""
        try:
            self._process(document_id)
        except (DocumentParseError, EmbeddingError) as exc:
            logger.info("Document %s could not be processed: %s", document_id, type(exc).__name__)
            self._fail(document_id, str(exc))
        except Exception:
            logger.exception("Processing document %s failed", document_id)
            self._fail(document_id, "Something went wrong while processing this document. Please try again.")

    def _process(self, document_id: uuid.UUID) -> None:
        settings = get_settings()
        with self._session_factory() as db:
            document = self._documents(db).claim(document_id)
            db.commit()
            if document is None:
                return
            user_id, content_type, key = document.user_id, document.content_type, document.storage_key

        # No database connection is held during this slow part.
        path = self._storage.path(key)
        if not path.is_file():
            raise DocumentParseError("The stored file is missing. Delete this document and upload it again.")
        parsed = parse_document(path, content_type, max_pages=settings.max_document_pages)
        chunks = chunk_blocks(parsed.blocks)
        if len(chunks) > settings.max_document_chunks:
            raise DocumentParseError("The document contains too much text. Split it into smaller files.")
        vectors = self._embedder.embed_passages([_embedding_text(c) for c in chunks])

        with self._session_factory() as db:
            # The user may have deleted it meanwhile; the lock keeps it in
            # place until the passages are saved.
            document = self._documents(db).lock(document_id)
            if document is None or document.status != DocumentStatus.PROCESSING:
                return
            self._chunks(db).replace_for_document(
                document_id,
                [
                    DocumentChunk(
                        document_id=document_id,
                        user_id=user_id,
                        position=position,
                        content=chunk.content,
                        heading=chunk.heading,
                        page_start=chunk.page_start,
                        page_end=chunk.page_end,
                        embedding=vector,
                    )
                    for position, (chunk, vector) in enumerate(zip(chunks, vectors, strict=True))
                ],
            )
            document.status = DocumentStatus.READY
            document.error_message = None
            document.page_count = parsed.page_count
            document.chunk_count = len(chunks)
            document.embedding_model = self._embedder.model
            document.processed_at = utcnow()
            db.commit()

    def _fail(self, document_id: uuid.UUID, message: str) -> None:
        try:
            with self._session_factory() as db:
                self._documents(db).mark_failed(document_id, message)
                db.commit()
        except Exception:
            logger.exception("Could not record the failure of document %s", document_id)


def _embedding_text(chunk: Chunk) -> str:
    """Later passages of a section don't repeat its heading, so add it."""
    if chunk.heading and chunk.heading not in chunk.content[: len(chunk.heading) + 10]:
        return f"{chunk.heading}\n{chunk.content}"
    return chunk.content


class IngestionQueue(IIngestionQueue):
    """Processes documents one at a time in a dedicated thread, so a burst of
    uploads can't use up the threads that serve requests. The queue is in
    memory: see `fail_interrupted_documents` for what happens on restart."""

    def __init__(self, service: IIngestionService):
        self._service = service
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="ingestion")

    def submit(self, document_id: uuid.UUID) -> None:
        self._executor.submit(self._service.process, document_id)

    def shutdown(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)


def fail_interrupted_documents(db: Session, documents: IDocumentRepository) -> int:
    """At startup nothing is being processed, so any document still waiting was
    lost with the previous process. Mark it failed so the user can retry.
    (Assumes a single API process, like the in-memory queue itself.)"""
    count = documents.fail_unfinished(INTERRUPTED_MESSAGE)
    db.commit()
    return count
