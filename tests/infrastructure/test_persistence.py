"""Persistence and migration checks against a file-backed database."""

from pathlib import Path

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.domain.entities.base import Base
from app.infrastructure.database.session import get_db
from app.main import app

ROOT = Path(__file__).resolve().parents[2]


def _alembic_config(url: str) -> Config:
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url)
    return cfg


def test_migrations_match_models_and_downgrade(tmp_path):
    url = f"sqlite:///{tmp_path / 'migrate.db'}"
    cfg = _alembic_config(url)
    command.upgrade(cfg, "head")

    engine = create_engine(url)
    with engine.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn, opts={"compare_type": True}), Base.metadata)
    assert diff == [], f"Models and migrations differ: {diff}"

    command.downgrade(cfg, "base")
    with engine.connect() as conn:
        tables = set(engine.dialect.get_table_names(conn)) - {"alembic_version"}
    assert tables == set()
    engine.dispose()


def _client_for(url: str) -> TestClient:
    engine = create_engine(url, connect_args={"check_same_thread": False})
    event.listen(engine, "connect", lambda c, _: c.execute("PRAGMA foreign_keys=ON"))
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    return TestClient(app), engine


def test_data_survives_application_restart(tmp_path):
    url = f"sqlite:///{tmp_path / 'persist.db'}"
    command.upgrade(_alembic_config(url), "head")

    try:
        # First "process": create data.
        client, engine = _client_for(url)
        client.post("/api/v1/auth/register", json={"email": "p@example.com", "password": "persist-pass"})
        token = client.post(
            "/api/v1/auth/login", data={"username": "p@example.com", "password": "persist-pass"}
        ).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        sid = client.post("/api/v1/chat/sessions", json={"title": "Kept"}, headers=headers).json()["id"]
        client.post(f"/api/v1/chat/sessions/{sid}/messages", json={"content": "still here"}, headers=headers)
        engine.dispose()

        # Second "process": brand new engine and client over the same database.
        client, engine = _client_for(url)
        detail = client.get(f"/api/v1/chat/sessions/{sid}", headers=headers).json()
        assert detail["title"] == "Kept"
        assert [m["content"] for m in detail["messages"]] == ["still here"]
        engine.dispose()
    finally:
        app.dependency_overrides.clear()
