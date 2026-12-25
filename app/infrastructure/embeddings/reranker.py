import threading
from pathlib import Path

from app.domain.interfaces.reranker import IReranker


class LocalReranker(IReranker):
    """A cross-encoder reads the question and passage together: more accurate
    than comparing vectors, but far slower, so it only sees the finalists."""

    def __init__(self, model: str, cache_dir: Path):
        self._model_name = model
        self._cache_dir = cache_dir
        self._loaded = None
        self._lock = threading.Lock()

    def scores(self, query: str, texts: list[str]) -> list[float]:
        with self._lock:
            if self._loaded is None:
                from fastembed.rerank.cross_encoder import TextCrossEncoder

                self._loaded = TextCrossEncoder(self._model_name, cache_dir=str(self._cache_dir))
        return list(self._loaded.rerank(query, texts, batch_size=8))
