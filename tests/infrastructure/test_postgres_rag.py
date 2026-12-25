"""Vector and full-text search on real PostgreSQL with pgvector.

Skipped unless TEST_POSTGRES_URL names a database used ONLY for tests: its
tables are dropped and recreated. The database needs the vector extension.
"""

import os
import uuid

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.application.rag.retrieval import Retriever
from app.domain.entities import Document, DocumentChunk, User
from app.domain.entities.base import Base
from app.domain.enum.document_status import DocumentStatus
from app.infrastructure.embeddings.providers import FakeEmbeddingProvider
from app.infrastructure.vectorstore.chunk_repository import ChunkRepository
from tests.infrastructure.test_persistence import _alembic_config

URL = os.environ.get("TEST_POSTGRES_URL", "")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_POSTGRES_URL is not set")

EMBEDDER = FakeEmbeddingProvider()


@pytest.fixture(scope="module")
def engine():
    assert "test" in URL.rsplit("/", 1)[-1], "Refusing to reset a database whose name doesn't contain 'test'."
    cfg = _alembic_config(URL.replace("%", "%%"))
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    engine = create_engine(URL)
    yield engine
    engine.dispose()


@pytest.fixture()
def db(engine):
    with sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)() as session:
        session.execute(text("DELETE FROM users"))
        session.commit()
        yield session


def add_document(db, user, texts, *, status=DocumentStatus.READY, model=EMBEDDER.model, name="d.txt") -> Document:
    document = Document(user_id=user.id, filename=name, content_type="text/plain", file_size=1, status=status,
                        embedding_model=model)
    db.add(document)
    db.flush()
    ChunkRepository(db).replace_for_document(
        document.id,
        [
            DocumentChunk(document_id=document.id, user_id=user.id, position=i, content=t,
                          embedding=EMBEDDER.embed_query(t))
            for i, t in enumerate(texts)
        ],
    )
    db.commit()
    return document


def add_user(db) -> User:
    user = User(email=f"{uuid.uuid4()}@example.com", hashed_password="x")
    db.add(user)
    db.commit()
    return user


def contents(db, user, query, **kwargs) -> list[str]:
    return [p.content for p in Retriever(EMBEDDER).search(ChunkRepository(db), user.id, query, **kwargs)]


def test_migrations_match_models(engine):
    def include(obj, name, type_, reflected, compare_to):
        return name not in {
            "ix_document_chunks_embedding_hnsw", "ix_document_chunks_content_tsv", "content_tsv"
        }

    with engine.connect() as conn:
        context = MigrationContext.configure(conn, opts={"compare_type": True, "include_object": include})
        assert compare_metadata(context, Base.metadata) == []


@pytest.mark.parametrize("strategy", ["vector", "keyword", "hybrid"])
def test_best_passage_first_and_users_isolated(db, strategy):
    alice, bob = add_user(db), add_user(db)
    add_document(db, alice, ["refunds take thirty days", "the cat sleeps all day"])
    add_document(db, bob, ["refunds for bob are secret"])
    found = contents(db, alice, "refunds", strategy=strategy)
    assert found[0] == "refunds take thirty days"
    assert not any("bob" in c for c in found)


def test_keyword_search_stems_and_needs_only_some_words(db):
    user = add_user(db)
    add_document(db, user, ["Customers were refunded quickly.", "Nothing relevant."])
    assert contents(db, user, "how are refunds handled in Antarctica?", strategy="keyword") == [
        "Customers were refunded quickly."
    ]


@pytest.mark.parametrize("query", ["the of and", "a & b | !c", "it's 'quoted' <-> \\\\ :*", "x?a=1&b=2", "("])
def test_odd_queries_are_harmless(db, query):
    user = add_user(db)
    add_document(db, user, ["some text"])
    contents(db, user, query, strategy="hybrid")


def test_only_ready_documents_from_the_current_model(db):
    user = add_user(db)
    add_document(db, user, ["apple pending"], status=DocumentStatus.PROCESSING)
    add_document(db, user, ["apple other model"], model="other")
    current = add_document(db, user, ["apple current"])
    assert contents(db, user, "apple", strategy="vector") == ["apple current"]
    assert contents(db, user, "apple", document_ids=[current.id]) == ["apple current"]


def test_small_library_is_found_among_many_other_users_vectors(db):
    """Filtering after an approximate index scan can lose results; make sure
    a user with few passages still gets them."""
    crowd, user = add_user(db), add_user(db)
    add_document(db, crowd, [f"apple pie {i}" for i in range(3000)])
    add_document(db, user, ["apple tart", "apple cake"])
    db.execute(text("ANALYZE document_chunks"))
    assert sorted(contents(db, user, "apple pie", strategy="vector")) == ["apple cake", "apple tart"]
    db.execute(text("SET LOCAL enable_seqscan = off"))
    db.execute(text("SET LOCAL enable_bitmapscan = off"))
    assert sorted(contents(db, user, "apple pie", strategy="vector")) == ["apple cake", "apple tart"]


def test_keyword_search_can_use_its_index(db):
    user = add_user(db)
    add_document(db, user, [f"word{i} text" for i in range(500)])
    db.execute(text("SET LOCAL enable_seqscan = off"))
    plan = "\n".join(
        db.scalars(
            text(
                "EXPLAIN SELECT id FROM document_chunks "
                "WHERE content_tsv @@ 'word7'::tsquery"
            )
        )
    )
    assert "ix_document_chunks_content_tsv" in plan
