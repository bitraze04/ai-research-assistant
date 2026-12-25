import uuid
from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy import select

from app.core.Config import get_settings
from app.core.security import create_access_token
from app.domain.entities.user import User
from tests.conftest import login, register


def test_register_returns_user_without_password(client):
    body = register(client, "New.User@Example.com")
    assert body["email"] == "new.user@example.com"
    assert body["is_active"] is True
    assert "password" not in body and "hashed_password" not in body


def test_password_is_stored_as_hash(client, session_factory):
    register(client, "hash@example.com", "plain-text-password")
    with session_factory() as db:
        user = db.scalar(select(User).where(User.email == "hash@example.com"))
    assert user.hashed_password != "plain-text-password"
    assert user.hashed_password.startswith("$argon2")


def test_duplicate_email_is_rejected(client):
    register(client, "dup@example.com")
    response = client.post("/api/v1/auth/register", json={"email": "DUP@example.com", "password": "another-pass"})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


def test_register_validation_errors_use_consistent_format(client):
    response = client.post("/api/v1/auth/register", json={"email": "not-an-email", "password": "short"})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    fields = {tuple(d["loc"]) for d in error["details"]}
    assert ("body", "email") in fields and ("body", "password") in fields


def test_login_and_me(client):
    register(client, "me@example.com")
    token = login(client, "ME@example.com")
    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["email"] == "me@example.com"


def test_login_wrong_password(client):
    register(client, "wrong@example.com")
    response = client.post("/api/v1/auth/login", data={"username": "wrong@example.com", "password": "nope-nope"})
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Incorrect email or password."


def test_login_unknown_email_gives_same_error(client):
    response = client.post("/api/v1/auth/login", data={"username": "ghost@example.com", "password": "whatever1"})
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Incorrect email or password."


def test_inactive_user_cannot_log_in_or_use_token(client, session_factory):
    register(client, "inactive@example.com")
    token = login(client, "inactive@example.com")
    with session_factory() as db:
        user = db.scalar(select(User).where(User.email == "inactive@example.com"))
        user.is_active = False
        db.commit()
    assert client.post(
        "/api/v1/auth/login", data={"username": "inactive@example.com", "password": "correct-horse-battery"}
    ).status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_me_requires_authentication(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json()["error"]["code"] == "not_authenticated"


def test_invalid_and_tampered_tokens_rejected(client):
    register(client, "tamper@example.com")
    token = login(client, "tamper@example.com")
    for bad in ("garbage", token[:-2] + ("aa" if not token.endswith("aa") else "bb")):
        response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {bad}"})
        assert response.status_code == 401


def test_expired_token_rejected(client):
    body = register(client, "expired@example.com")
    settings = get_settings()
    past = datetime.now(timezone.utc) - timedelta(hours=1)
    token = jwt.encode(
        {"sub": body["id"], "iat": past, "exp": past + timedelta(minutes=1), "type": "access"},
        settings.secret_key,
        algorithm=settings.algorithm,
    )
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_token_for_nonexistent_user_rejected(client):
    token, _ = create_access_token(uuid.uuid4())
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401
