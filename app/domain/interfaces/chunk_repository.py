import uuid
from abc import ABC, abstractmethod

from app.domain.dtos.retrieval import RetrievedPassage
from app.domain.entities.document_chunk import DocumentChunk


class IChunkRepository(ABC):
    """Document passages. Every search is limited to one user's ready documents."""

    @abstractmethod
    def replace_for_document(self, document_id: uuid.UUID, chunks: list[DocumentChunk]) -> None: ...

    @abstractmethod
    def get_passages(self, user_id: uuid.UUID, chunk_ids: list[int]) -> dict[int, RetrievedPassage]: ...

    @abstractmethod
    def vector_search(
        self, user_id: uuid.UUID, vector: list[float], *, model: str, limit: int,
        document_ids: list[uuid.UUID] | None = None,
    ) -> list[int]:
        """IDs of the passages closest in meaning, best first."""

    @abstractmethod
    def keyword_search(
        self, user_id: uuid.UUID, query: str, *, limit: int, document_ids: list[uuid.UUID] | None = None
    ) -> list[int]:
        """IDs of passages containing any of the query's words, best first."""
