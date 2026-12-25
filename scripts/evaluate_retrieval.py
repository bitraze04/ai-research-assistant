"""Compare retrieval strategies on the labelled questions in evaluation/.

    python scripts/evaluate_retrieval.py [--rerank] [--misses]
"""

import argparse
import json
import sys
import tempfile
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sqlalchemy import delete, select  # noqa: E402

from app.api.Dependencies import build_ingestion_service, get_document_service, get_embedding_provider  # noqa: E402
from app.application.rag.retrieval import Retriever  # noqa: E402
from app.core.Config import get_settings  # noqa: E402
from app.domain.entities import Document, DocumentChunk, User  # noqa: E402
from app.domain.enum.document_status import DocumentStatus  # noqa: E402
from app.infrastructure.database.session import SessionLocal  # noqa: E402
from app.infrastructure.embeddings.reranker import LocalReranker  # noqa: E402
from app.infrastructure.storage.local import LocalFileStorage  # noqa: E402
from app.infrastructure.vectorstore.chunk_repository import ChunkRepository  # noqa: E402

TOP_K = 5


def normalize(text: str) -> str:
    return " ".join(text.split()).lower()


def index_corpus(db, user: User, storage: LocalFileStorage) -> None:
    service = build_ingestion_service(SessionLocal, storage, get_embedding_provider())
    started = time.perf_counter()
    for path in sorted((ROOT / "evaluation" / "corpus").iterdir()):
        with path.open("rb") as file:
            document = get_document_service(db, storage).upload(user, file, path.name)
        service.process(document.id)
        db.refresh(document)
        if document.status != DocumentStatus.READY:
            sys.exit(f"{path.name} failed: {document.error_message}")
    count = len(db.scalars(select(DocumentChunk.id).where(DocumentChunk.user_id == user.id)).all())
    print(f"Indexed {count} passages in {time.perf_counter() - started:.1f} s\n")


def check_labels(db, user: User, questions: list[dict]) -> None:
    passages = [normalize(t) for t in db.scalars(select(DocumentChunk.content).where(DocumentChunk.user_id == user.id))]
    bad = [q["question"] for q in questions if not any(normalize(q["answer_contains"]) in p for p in passages)]
    if bad:
        sys.exit("No passage contains the expected phrase for:\n  " + "\n  ".join(bad))


def evaluate(db, user: User, questions: list[dict], name: str, retriever: Retriever, strategy, show_misses: bool):
    ranks: list[int | None] = []
    started = time.perf_counter()
    for q in questions:
        found = retriever.search(ChunkRepository(db), user.id, q["question"], limit=TOP_K, strategy=strategy)
        expected = normalize(q["answer_contains"])
        ranks.append(next((i for i, p in enumerate(found, 1) if expected in normalize(p.content)), None))
    latency = (time.perf_counter() - started) / len(questions) * 1000

    def recall(k: int, kind: str | None = None) -> float:
        chosen = [r for r, q in zip(ranks, questions, strict=True) if kind in (None, q["kind"])]
        return sum(r is not None and r <= k for r in chosen) / len(chosen)

    mrr = sum(1 / r for r in ranks if r) / len(ranks)
    print(
        f"{name:<16}{recall(1):>9.0%}{recall(3):>10.0%}{recall(5):>10.0%}{mrr:>8.2f}"
        f"{recall(5, 'paraphrase'):>13.0%}{recall(5, 'keyword'):>10.0%}{latency:>9.0f} ms"
    )
    if show_misses:
        for r, q in zip(ranks, questions, strict=True):
            if r is None:
                print(f"    missed: {q['question']}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rerank", action="store_true", help="also evaluate hybrid search with reranking")
    parser.add_argument("--misses", action="store_true", help="list the questions each strategy missed")
    args = parser.parse_args()
    questions = json.loads((ROOT / "evaluation" / "questions.json").read_text(encoding="utf-8"))

    with SessionLocal() as db, tempfile.TemporaryDirectory() as folder:
        user = User(email=f"eval-{uuid.uuid4()}@example.com", hashed_password="!", is_active=False)
        db.add(user)
        db.commit()
        try:
            index_corpus(db, user, LocalFileStorage(Path(folder)))
            check_labels(db, user, questions)
            embedder = get_embedding_provider()
            embedder.embed_query("warm up")
            print(f"{len(questions)} questions, model {embedder.model}")
            print(f"{'strategy':<16}{'recall@1':>9}{'recall@3':>10}{'recall@5':>10}{'MRR':>8}"
                  f"{'paraphr.@5':>13}{'keyw.@5':>10}{'time':>12}")
            for strategy in ("vector", "keyword", "hybrid"):
                evaluate(db, user, questions, strategy, Retriever(embedder), strategy, args.misses)
            if args.rerank:
                settings = get_settings()
                reranker = LocalReranker(settings.reranker_model, settings.model_cache_dir)
                reranker.scores("warm up", ["text"])
                evaluate(db, user, questions, "hybrid + rerank", Retriever(embedder, reranker), "hybrid", args.misses)
        finally:
            db.rollback()
            db.execute(delete(Document).where(Document.user_id == user.id))
            db.execute(delete(User).where(User.id == user.id))
            db.commit()


if __name__ == "__main__":
    main()
