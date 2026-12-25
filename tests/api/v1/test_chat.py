import uuid

import pytest

BASE = "/api/v1/chat/sessions"


def create_session(client, headers, title="Research notes") -> dict:
    response = client.post(BASE, json={"title": title}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def test_create_and_list_sessions(client, alice):
    first = create_session(client, alice, "First")
    second = create_session(client, alice, "Second")
    response = client.get(BASE, headers=alice)
    assert response.status_code == 200
    ids = [s["id"] for s in response.json()]
    assert set(ids) == {first["id"], second["id"]}


def test_default_title(client, alice):
    response = client.post(BASE, json={}, headers=alice)
    assert response.status_code == 201
    assert response.json()["title"] == "New conversation"


def test_blank_title_rejected(client, alice):
    response = client.post(BASE, json={"title": "   "}, headers=alice)
    assert response.status_code == 422


def test_messages_persist_in_order(client, alice):
    session = create_session(client, alice)
    for text in ("one", "two", "three"):
        response = client.post(f"{BASE}/{session['id']}/messages", json={"content": text}, headers=alice)
        assert response.status_code == 201
        assert response.json()["role"] == "user"

    messages = client.get(f"{BASE}/{session['id']}/messages", headers=alice).json()
    assert [m["content"] for m in messages] == ["one", "two", "three"]

    detail = client.get(f"{BASE}/{session['id']}", headers=alice).json()
    assert [m["content"] for m in detail["messages"]] == ["one", "two", "three"]


def test_messages_pagination(client, alice):
    session = create_session(client, alice)
    for i in range(5):
        client.post(f"{BASE}/{session['id']}/messages", json={"content": f"m{i}"}, headers=alice)
    page = client.get(f"{BASE}/{session['id']}/messages?limit=2&offset=2", headers=alice).json()
    assert [m["content"] for m in page] == ["m2", "m3"]
    assert client.get(f"{BASE}?limit=0", headers=alice).status_code == 422
    assert client.get(f"{BASE}?limit=101", headers=alice).status_code == 422


def test_blank_message_rejected(client, alice):
    session = create_session(client, alice)
    response = client.post(f"{BASE}/{session['id']}/messages", json={"content": "  \n "}, headers=alice)
    assert response.status_code == 422


def test_client_cannot_set_message_role(client, alice):
    session = create_session(client, alice)
    response = client.post(
        f"{BASE}/{session['id']}/messages", json={"content": "hi", "role": "assistant"}, headers=alice
    )
    assert response.status_code == 201
    assert response.json()["role"] == "user"


def test_recently_active_session_listed_first(client, alice, session_factory):
    from datetime import datetime, timedelta, timezone

    from app.domain.entities.chat import ChatSession

    older = create_session(client, alice, "Older")
    newer = create_session(client, alice, "Newer")
    # Pin timestamps so the test does not depend on clock resolution.
    base = datetime.now(timezone.utc) - timedelta(hours=1)
    with session_factory() as db:
        db.get(ChatSession, uuid.UUID(older["id"])).updated_at = base
        db.get(ChatSession, uuid.UUID(newer["id"])).updated_at = base + timedelta(minutes=1)
        db.commit()
    assert client.get(BASE, headers=alice).json()[0]["id"] == newer["id"]

    client.post(f"{BASE}/{older['id']}/messages", json={"content": "bump"}, headers=alice)
    assert client.get(BASE, headers=alice).json()[0]["id"] == older["id"]


def test_delete_session_removes_messages(client, alice, session_factory):
    from sqlalchemy import func, select

    from app.domain.entities.chat import Message

    session = create_session(client, alice)
    client.post(f"{BASE}/{session['id']}/messages", json={"content": "bye"}, headers=alice)

    assert client.delete(f"{BASE}/{session['id']}", headers=alice).status_code == 204
    assert client.get(f"{BASE}/{session['id']}", headers=alice).status_code == 404
    with session_factory() as db:
        count = db.scalar(select(func.count()).select_from(Message))
    assert count == 0


def test_unknown_session_returns_404(client, alice):
    response = client.get(f"{BASE}/{uuid.uuid4()}", headers=alice)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_malformed_session_id_returns_422(client, alice):
    assert client.get(f"{BASE}/not-a-uuid", headers=alice).status_code == 422


@pytest.mark.parametrize(
    "method,suffix,body",
    [
        ("post", "", {"title": "x"}),
        ("get", "", None),
        ("get", "/{id}", None),
        ("delete", "/{id}", None),
        ("post", "/{id}/messages", {"content": "x"}),
        ("get", "/{id}/messages", None),
    ],
)
def test_chat_endpoints_require_auth(client, method, suffix, body):
    url = BASE + suffix.format(id=uuid.uuid4())
    kwargs = {"json": body} if body is not None else {}
    assert getattr(client, method)(url, **kwargs).status_code == 401


def test_users_cannot_access_each_others_sessions(client, alice, bob):
    session = create_session(client, alice, "Alice private")
    client.post(f"{BASE}/{session['id']}/messages", json={"content": "secret"}, headers=alice)
    sid = session["id"]

    # Bob sees nothing in his list and gets 404 for every operation on Alice's session.
    assert client.get(BASE, headers=bob).json() == []
    assert client.get(f"{BASE}/{sid}", headers=bob).status_code == 404
    assert client.get(f"{BASE}/{sid}/messages", headers=bob).status_code == 404
    assert client.post(f"{BASE}/{sid}/messages", json={"content": "intrusion"}, headers=bob).status_code == 404
    assert client.delete(f"{BASE}/{sid}", headers=bob).status_code == 404

    # Alice's data is untouched.
    messages = client.get(f"{BASE}/{sid}/messages", headers=alice).json()
    assert [m["content"] for m in messages] == ["secret"]
