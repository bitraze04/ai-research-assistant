"""Find the passages of a user's documents that best match a question."""

import logging
import uuid
from typing import Literal

from app.domain.dtos.retrieval import RetrievedPassage
from app.domain.interfaces.chunk_repository import IChunkRepository
from app.domain.interfaces.embedding_provider import IEmbeddingProvider
from app.domain.interfaces.reranker import IReranker

logger = logging.getLogger(__name__)

Strategy = Literal["vector", "keyword", "hybrid"]

CANDIDATES = 30  # taken from each search before combining
RRF_K = 60  # the usual constant: dampens the advantage of the very top ranks
RERANK_CANDIDATES = 10  # each costs ~40 ms of CPU; more found nothing extra in evaluation


def reciprocal_rank_fusion(rankings: list[list[int]]) -> list[int]:
    """Combine rankings by position, so scores on different scales never mix."""
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + 1 / (RRF_K + rank)
    return sorted(scores, key=lambda item: (-scores[item], item))


class Retriever:
    def __init__(self, embedder: IEmbeddingProvider, reranker: IReranker | None = None):
        self._embedder = embedder
        self._reranker = reranker

    def search(
        self,
        chunks: IChunkRepository,
        user_id: uuid.UUID,
        query: str,
        *,
        limit: int = 5,
        strategy: Strategy = "hybrid",
        document_ids: list[uuid.UUID] | None = None,
    ) -> list[RetrievedPassage]:
        candidates = max(CANDIDATES, limit)
        rankings = []
        if strategy != "keyword":
            vector = self._embedder.embed_query(query)
            rankings.append(
                chunks.vector_search(
                    user_id, vector, model=self._embedder.model, limit=candidates, document_ids=document_ids
                )
            )
        if strategy != "vector":
            rankings.append(chunks.keyword_search(user_id, query, limit=candidates, document_ids=document_ids))

        ranked = reciprocal_rank_fusion(rankings)[: RERANK_CANDIDATES if self._reranker else limit]
        rows = chunks.get_passages(user_id, ranked)
        passages = [rows[i] for i in ranked if i in rows]
        return self._rerank(query, passages)[:limit]

    def _rerank(self, query: str, passages: list[RetrievedPassage]) -> list[RetrievedPassage]:
        if self._reranker is None or len(passages) < 2:
            return passages
        try:
            scores = self._reranker.scores(query, [p.content for p in passages])
        except Exception:  # an optional refinement: the unrefined order still works
            logger.exception("Reranking failed; using the order from search")
            return passages
        return [p for _, p in sorted(zip(scores, passages, strict=True), key=lambda pair: -pair[0])]
