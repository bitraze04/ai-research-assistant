"""Backend additions made for the frontend: session rename (B1) and tool calls
returned on stored assistant messages (B2)."""

import json
import uuid

from app.domain.interfaces.llm_provider import ToolCall

CHAT = "/api/v1/chat/sessions"


def new_session(client, headers, title="Original"):
    return client.post(CHAT, json={"title": title}, headers=headers).json()


# --- B1: rename -------------------------------------------------------------------


def test_rename_session(client, alice):
    session = new_session(client, alice)
    response = client.patch(f"{CHAT}/{session['id']}", json={"title": "  Renamed  "}, headers=alice)
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Renamed"
    assert body["updated_at"] >= session["updated_at"]
    assert client.get(f"{CHAT}/{session['id']}", headers=alice).json()["title"] == "Renamed"


def test_rename_validation(client, alice):
    sid = new_session(client, alice)["id"]
    for payload in ({"title": "   "}, {"title": ""}, {"title": "x" * 256}, {}):
        response = client.patch(f"{CHAT}/{sid}", json=payload, headers=alice)
        assert response.status_code == 422, payload
        assert response.json()["error"]["code"] == "validation_error"


def test_rename_is_owner_only_and_requires_auth(client, alice, bob):
    sid = new_session(client, alice)["id"]
    assert client.patch(f"{CHAT}/{sid}", json={"title": "Hijacked"}, headers=bob).status_code == 404
    assert client.patch(f"{CHAT}/{sid}", json={"title": "Anon"}).status_code == 401
    assert client.patch(f"{CHAT}/{uuid.uuid4()}", json={"title": "x"}, headers=alice).status_code == 404
    assert client.get(f"{CHAT}/{sid}", headers=alice).json()["title"] == "Original"


def test_renamed_session_is_not_auto_titled(client, alice, fake_llm):
    sid = client.post(CHAT, json={}, headers=alice).json()["id"]  # default title
    client.patch(f"{CHAT}/{sid}", json={"title": "My own title"}, headers=alice)
    body = client.post(f"{CHAT}/{sid}/ask", json={"content": "hi"}, headers=alice).json()
    assert body["session_title"] == "My own title"
    assert len(fake_llm.calls) == 1  # no title-generation call


# --- B2: tool calls on stored messages ----------------------------------------------


def tc(name, args=None, id="c1"):
    return ToolCall(id=id, name=name, arguments=json.dumps(args or {}))


def test_tool_calls_survive_reload_in_order(client, alice, fake_llm):
    fake_llm.script(
        [tc("get_current_datetime", id="a"), tc("list_documents", {"limit": 999}, id="b")],
        [tc("search_conversations", {"query": "thesis"}, id="c")],
        "Answer.",
    )
    sid = new_session(client, alice)["id"]
    ask = client.post(f"{CHAT}/{sid}/ask", json={"content": "q"}, headers=alice).json()

    expected = [
        ("get_current_datetime", True, None),
        ("list_documents", False, "invalid_arguments"),
        ("search_conversations", True, None),
    ]
    simplify = lambda calls: [(c["name"], c["ok"], c["error_code"]) for c in calls]  # noqa: E731
    assert simplify(ask["tool_calls"]) == expected
    assert simplify(ask["assistant_message"]["tool_calls"]) == expected

    # After a "reload": both the session detail and the message list return them.
    detail = client.get(f"{CHAT}/{sid}", headers=alice).json()
    user_msg, assistant_msg = detail["messages"]
    assert user_msg["tool_calls"] == []
    assert simplify(assistant_msg["tool_calls"]) == expected
    listed = client.get(f"{CHAT}/{sid}/messages", headers=alice).json()
    assert simplify(listed[1]["tool_calls"]) == expected


def test_each_reply_gets_only_its_own_tool_calls(client, alice, fake_llm):
    fake_llm.script([tc("get_current_datetime")], "First.", "Second, no tools.")
    sid = new_session(client, alice)["id"]
    client.post(f"{CHAT}/{sid}/ask", json={"content": "1"}, headers=alice)
    client.post(f"{CHAT}/{sid}/ask", json={"content": "2"}, headers=alice)
    messages = client.get(f"{CHAT}/{sid}/messages", headers=alice).json()
    assert [len(m["tool_calls"]) for m in messages] == [0, 1, 0, 0]


def test_plain_messages_have_empty_tool_calls(client, alice):
    sid = new_session(client, alice)["id"]
    stored = client.post(f"{CHAT}/{sid}/messages", json={"content": "note"}, headers=alice).json()
    assert stored["tool_calls"] == []
