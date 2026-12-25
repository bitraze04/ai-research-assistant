"""Embedding providers: local, remote API, and a fake for tests."""

import hashlib
import math
import re
import threading
from pathlib import Path

from openai import OpenAI, OpenAIError

from app.domain.entities.document_chunk import EMBEDDING_DIMENSIONS
from app.domain.exceptions.documents import EmbeddingError
from app.domain.interfaces.embedding_provider import IEmbeddingProvider

BATCH_SIZE = 16  # small batches keep memory use low


class LocalEmbeddingProvider(IEmbeddingProvider):
    """Runs the model on this machine's CPU. It is downloaded on first use and
    loaded lazily, so starting the API stays fast."""

    def __init__(self, model: str, cache_dir: Path):
        self._model_name = model
        self._cache_dir = cache_dir
        self._loaded = None
        self._lock = threading.Lock()

    @property
    def model(self) -> str:
        return self._model_name

    def _get(self):
        with self._lock:
            if self._loaded is None:
                from fastembed import TextEmbedding  # slow import, only when needed

                try:
                    self._loaded = TextEmbedding(self._model_name, cache_dir=str(self._cache_dir))
                except Exception as exc:
                    raise EmbeddingError(
                        "The search model couldn't be loaded. The first use needs an internet connection."
                    ) from exc
            return self._loaded

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        return _checked([v.tolist() for v in self._get().passage_embed(texts, batch_size=BATCH_SIZE)], len(texts))

    def embed_query(self, text: str) -> list[float]:
        return _checked([v.tolist() for v in self._get().query_embed(text)], 1)[0]


class OpenAICompatibleEmbeddingProvider(IEmbeddingProvider):
    """Any API with an OpenAI-style /embeddings endpoint that can return
    vectors of the size we store. Document text is sent to that API."""

    def __init__(self, *, api_key: str, base_url: str, model: str, http_client=None):
        self._model_name = model
        self._client = (
            OpenAI(api_key=api_key, base_url=base_url, timeout=60, http_client=http_client) if api_key else None
        )

    @property
    def model(self) -> str:
        return self._model_name

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        if self._client is None:
            raise EmbeddingError("The search model isn't configured (EMBEDDING_API_KEY is missing).")
        vectors: list[list[float]] = []
        for start in range(0, len(texts), 64):
            batch = texts[start : start + 64]
            try:
                response = self._client.embeddings.create(
                    model=self._model_name, input=batch, dimensions=EMBEDDING_DIMENSIONS, encoding_format="float"
                )
            except OpenAIError as exc:
                raise EmbeddingError("The embedding service request failed. Please try again.") from exc
            vectors.extend(_normalize(d.embedding) for d in sorted(response.data, key=lambda d: d.index))
        return _checked(vectors, len(texts))

    def embed_query(self, text: str) -> list[float]:
        return self.embed_passages([text])[0]


class FakeEmbeddingProvider(IEmbeddingProvider):
    """Deterministic, for tests: texts sharing words get similar vectors."""

    model = "fake-embedding"

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_query(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        vector = [0.0] * EMBEDDING_DIMENSIONS
        for word in re.findall(r"\w+", text.lower()):
            vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % EMBEDDING_DIMENSIONS] += 1.0
        return _normalize(vector)


def _normalize(vector: list[float]) -> list[float]:
    length = math.sqrt(sum(x * x for x in vector)) or 1.0
    return [x / length for x in vector]


def _checked(vectors: list[list[float]], expected: int) -> list[list[float]]:
    if len(vectors) != expected or any(len(v) != EMBEDDING_DIMENSIONS for v in vectors):
        raise EmbeddingError(f"The embedding model must return one {EMBEDDING_DIMENSIONS}-dimension vector per text.")
    return vectors
