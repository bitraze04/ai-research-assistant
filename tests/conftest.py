import os

# Isolated test configuration: set before any app module reads settings.
os.environ["APP_ENV"] = "test"
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough-for-hs256-signing"
os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"

# Never read the developer's real .env (it holds real keys) during tests.
from app.core.Config import Settings  # noqa: E402

Settings.model_config["env_file"] = None

from collections.abc import Callable, Iterator  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, event  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

import app.domain.entities  # noqa: E402, F401
from app.api.Dependencies import (  # noqa: E402
    build_ingestion_service,
    get_embedding_provider,
    get_ingestion_queue,
    get_llm_provider,
    get_storage,
)
from app.application.services.ingestion_service import IngestionService  # noqa: E402
from app.domain.entities.base import Base  # noqa: E402
from app.domain.exceptions.documents import EmbeddingError  # noqa: E402
from app.infrastructure.database.session import get_db  # noqa: E402
from app.infrastructure.embeddings.providers import FakeEmbeddingProvider  # noqa: E402
from app.infrastructure.llm.fake import FakeLLMProvider  # noqa: E402
from app.infrastructure.storage.local import LocalFileStorage  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def engine():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def session_factory(engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture()
def fake_llm() -> FakeLLMProvider:
    return FakeLLMProvider()


class SwitchableEmbedder(FakeEmbeddingProvider):
    """The fake embedder, with a switch to simulate an outage."""

    fail = False

    def embed_query(self, text: str) -> list[float]:
        if self.fail:
            raise EmbeddingError("Embedding is down.")
        return super().embed_query(text)


class InlineQueue:
    """Processes documents immediately, so tests don't have to wait."""

    def __init__(self, service: IngestionService):
        self.submit = service.process


@pytest.fixture()
def embedder() -> SwitchableEmbedder:
    return SwitchableEmbedder()


@pytest.fixture()
def storage(tmp_path) -> LocalFileStorage:
    return LocalFileStorage(tmp_path / "storage")


@pytest.fixture()
def client(session_factory, fake_llm, embedder, storage) -> Iterator[TestClient]:
    def override_get_db() -> Iterator[Session]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_llm_provider] = lambda: fake_llm
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_embedding_provider] = lambda: embedder
    app.dependency_overrides[get_ingestion_queue] = lambda: InlineQueue(
        build_ingestion_service(session_factory, storage, embedder)
    )
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def register(client: TestClient, email: str, password: str = "correct-horse-battery") -> dict:
    response = client.post("/api/v1/auth/register", json={"email": email, "password": password})
    assert response.status_code == 201, response.text
    return response.json()


def login(client: TestClient, email: str, password: str = "correct-horse-battery") -> str:
    response = client.post("/api/v1/auth/login", data={"username": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture()
def make_user(client) -> Callable[[str], dict[str, str]]:
    """Register and log in a user; return Authorization headers."""

    def _make(email: str) -> dict[str, str]:
        register(client, email)
        return {"Authorization": f"Bearer {login(client, email)}"}

    return _make


@pytest.fixture()
def alice(make_user) -> dict[str, str]:
    return make_user("alice@example.com")


@pytest.fixture()
def bob(make_user) -> dict[str, str]:
    return make_user("bob@example.com")
