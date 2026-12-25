"""The MCP server: keys, protocol, and isolation between users."""

import json

import pytest
from sqlalchemy import select

from app.domain.entities.tool_invocation import ToolInvocation
from app.domain.entities.user import User

MCP = "/api/v1/mcp"
KEY = f"{MCP}/key"


def rpc(client, key, method, params=None):
    headers = {"Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-06-18"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    return client.post(MCP, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}, headers=headers)


def call_tool(client, key, name, arguments=None):
    response = rpc(client, key, "tools/call", {"name": name, "arguments": arguments or {}})
    assert response.status_code == 200, response.text
    result = response.json()["result"]
    return result.get("isError", False), json.loads(result["content"][0]["text"])


@pytest.fixture()
def make_key(client):
    return lambda user: client.post(KEY, headers=user).json()["key"]


def upload(client, user, text):
    response = client.post("/api/v1/documents/upload", headers=user, files={"file": ("policy.txt", text.encode())})
    assert response.status_code == 201, response.text


def test_connects_and_lists_read_only_tools(client, alice, make_key):
    key = make_key(alice)
    init = rpc(client, key, "initialize", {
        "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"},
    })
    assert init.status_code == 200 and "tools" in init.json()["result"]["capabilities"]
    tools = rpc(client, key, "tools/list").json()["result"]["tools"]
    assert {t["name"] for t in tools} == {
        "get_current_datetime", "calculate", "list_documents", "search_conversations", "search_documents",
    }
    assert all(t["annotations"]["readOnlyHint"] and t["inputSchema"]["type"] == "object" for t in tools)


def test_searches_only_the_key_owners_documents(client, alice, bob, make_key):
    upload(client, alice, "Returns are accepted for 37 days after delivery.")
    failed, found = call_tool(client, make_key(alice), "search_documents", {"query": "returns after delivery"})
    assert not failed and "37 days" in found["passages"][0]["text"]

    bobs = make_key(bob)
    assert call_tool(client, bobs, "search_documents", {"query": "returns after delivery"})[1]["passages"] == []
    assert call_tool(client, bobs, "list_documents")[1]["total_matches"] == 0


def test_tool_errors_are_results_and_calls_are_audited(client, alice, make_key, session_factory):
    key = make_key(alice)
    assert call_tool(client, key, "calculate", {"expression": "2+2"}) == (
        False, {"expression": "2+2", "result": "4"},
    )
    assert call_tool(client, key, "calculate", {"expression": "1/0"})[0]
    assert call_tool(client, key, "delete_everything")[0]
    with session_factory() as db:
        calls = db.scalars(select(ToolInvocation)).all()
        assert sorted((c.tool_name, c.ok, c.session_id) for c in calls) == [
            ("calculate", False, None), ("calculate", True, None), ("delete_everything", False, None),
        ]


def test_keys_and_login_tokens_are_not_interchangeable(client, alice, make_key):
    key = make_key(alice)
    assert client.get("/api/v1/documents", headers={"Authorization": f"Bearer {key}"}).status_code == 401
    assert client.post(KEY, headers={"Authorization": f"Bearer {key}"}).status_code == 401
    login_token = alice["Authorization"].removeprefix("Bearer ")
    for wrong in (None, "rka_wrong", login_token):
        response = rpc(client, wrong, "tools/list")
        assert response.status_code == 401
        assert response.headers["WWW-Authenticate"] == "Bearer"


def test_replacing_or_deleting_a_key_stops_the_old_one(client, alice, make_key):
    assert client.get(KEY, headers=alice).json() == {"created_at": None}
    first, second = make_key(alice), make_key(alice)
    assert rpc(client, first, "tools/list").status_code == 401
    assert rpc(client, second, "tools/list").status_code == 200
    assert client.get(KEY, headers=alice).json()["created_at"]
    assert client.delete(KEY, headers=alice).status_code == 204
    assert rpc(client, second, "tools/list").status_code == 401


def test_only_a_hash_is_stored_and_inactive_users_are_refused(client, alice, make_key, session_factory):
    key = make_key(alice)
    with session_factory() as db:
        user = db.scalar(select(User))
        assert key not in (user.mcp_key_hash or "") and len(user.mcp_key_hash) == 64
        user.is_active = False
        db.commit()
    assert rpc(client, key, "tools/list").status_code == 401


def test_other_methods_and_oversized_requests_are_refused(client, alice, make_key):
    key = make_key(alice)
    assert client.get(MCP, headers={"Authorization": f"Bearer {key}"}).status_code == 405
    assert rpc(client, key, "tools/call", {"name": "calculate", "arguments": {"x": "a" * 300_000}}).status_code == 413
