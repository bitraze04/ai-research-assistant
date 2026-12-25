"""Tool calling: registry safety, built-in tools, and the agent loop in /ask."""

import json
import uuid

import pytest
from pydantic import BaseModel
from sqlalchemy import select

from app.application.tools.base import Tool, ToolContext, ToolError
from app.application.tools.builtin import BUILTIN_TOOLS
from app.application.tools.registry import ToolRegistry
from app.domain.entities.tool_invocation import ToolInvocation
from app.domain.entities.user import User
from app.domain.exceptions.llm import LLMUnavailableError
from app.domain.interfaces.llm_provider import ToolCall
from app.infrastructure.persistence.chat_repository import ChatRepository
from app.infrastructure.persistence.document_repository import DocumentRepository
from app.infrastructure.vectorstore.chunk_repository import ChunkRepository

CHAT = "/api/v1/chat/sessions"


def call(name, args="{}", id="c1"):
    return ToolCall(id=id, name=name, arguments=args if isinstance(args, str) else json.dumps(args))


def run(name, args, user, db, session_id=None):
    ctx = ToolContext(
        user=user,
        chats=ChatRepository(db),
        documents=DocumentRepository(db),
        chunks=ChunkRepository(db),
        session_id=session_id,
    )
    outcome = ToolRegistry(BUILTIN_TOOLS).execute(call(name, args), ctx)
    return outcome, json.loads(outcome.content)


def user_by_email(db, email) -> User:
    return db.scalar(select(User).where(User.email == email))


# --- registry -------------------------------------------------------------------


class EchoArgs(BaseModel):
    text: str
    times: int = 1


def make_registry(*extra: Tool, **kwargs) -> ToolRegistry:
    echo = Tool("echo", "Echo text.", EchoArgs, lambda ctx, a: {"echo": a.text * a.times})
    return ToolRegistry([echo, *extra], **kwargs)


CTX = ToolContext(user=None, chats=None, documents=None, chunks=None)  # registry-only tests never touch data


def test_registry_specs_expose_json_schema():
    spec = make_registry().specs()[0]
    assert spec.name == "echo"
    assert spec.parameters["type"] == "object"
    assert spec.parameters["required"] == ["text"]
    assert "title" not in spec.parameters


def test_registry_runs_valid_call():
    outcome = make_registry().execute(call("echo", {"text": "ab", "times": 2}), CTX)
    assert outcome.ok and json.loads(outcome.content) == {"echo": "abab"}


@pytest.mark.parametrize(
    "tool_call,code",
    [
        (call("nope"), "unknown_tool"),
        (call("echo", "not json"), "invalid_arguments"),
        (call("echo", "[1, 2]"), "invalid_arguments"),
        (call("echo", {}), "invalid_arguments"),
        (call("echo", {"text": "x", "times": "many"}), "invalid_arguments"),
    ],
)
def test_registry_rejects_bad_calls_without_raising(tool_call, code):
    outcome = make_registry().execute(tool_call, CTX)
    assert not outcome.ok and outcome.error_code == code
    assert "error" in json.loads(outcome.content)


def test_registry_validation_errors_name_the_field():
    outcome = make_registry().execute(call("echo", {"times": 2}), CTX)
    assert json.loads(outcome.content)["details"][0]["field"] == "text"


def test_tool_error_message_is_shown_but_crash_details_are_hidden():
    def expected(ctx, a):
        raise ToolError("Nothing found for that.")

    def crash(ctx, a):
        raise RuntimeError("SELECT * FROM secrets")

    registry = make_registry(Tool("expected", "x", EchoArgs, expected), Tool("crash", "x", EchoArgs, crash))
    out1 = registry.execute(call("expected", {"text": "x"}), CTX)
    out2 = registry.execute(call("crash", {"text": "x"}), CTX)
    assert (out1.error_code, json.loads(out1.content)["error"]) == ("tool_error", "Nothing found for that.")
    assert out2.error_code == "tool_failed" and "secrets" not in out2.content


def test_side_effect_tools_are_refused_unless_allowed():
    ran = []
    writer = Tool("writer", "Writes.", EchoArgs, lambda c, a: ran.append(1), read_only=False)
    assert make_registry(writer).execute(call("writer", {"text": "x"}), CTX).error_code == "permission_denied"
    assert ran == []
    assert make_registry(writer, allow_side_effects=True).execute(call("writer", {"text": "x"}), CTX).ok


def test_long_results_are_truncated():
    big = Tool("big", "Big.", EchoArgs, lambda c, a: {"data": "x" * (Tool.max_result_chars * 2)})
    outcome = make_registry(big).execute(call("big", {"text": "x"}), CTX)
    assert len(outcome.content) < Tool.max_result_chars + 200
    assert json.loads(outcome.content)["truncated"] is True


def test_registry_rejects_bad_or_duplicate_names():
    with pytest.raises(ValueError):
        ToolRegistry([Tool("bad name!", "x", EchoArgs, lambda c, a: None)])
    with pytest.raises(ValueError):
        make_registry(Tool("echo", "dup", EchoArgs, lambda c, a: None))


# --- built-in tools ---------------------------------------------------------------


def test_current_datetime(session_factory):
    with session_factory() as db:
        outcome, body = run("get_current_datetime", {"timezone": "Asia/Kolkata"}, None, db)
        assert outcome.ok and body["datetime"].endswith("+05:30")
        outcome, body = run("get_current_datetime", {"timezone": "Mars/Base"}, None, db)
        assert outcome.error_code == "tool_error" and "Unknown timezone" in body["error"]


def test_list_documents_is_scoped_to_the_user(client, alice, bob, session_factory):
    for name, headers in [("alice_report.txt", alice), ("alice_notes.txt", alice), ("bob_secret_report.txt", bob)]:
        files = {"file": (name, name.encode())}
        assert client.post("/api/v1/documents/upload", files=files, headers=headers).status_code == 201
    with session_factory() as db:
        a = user_by_email(db, "alice@example.com")
        _, body = run("list_documents", {}, a, db)
        assert sorted(d["filename"] for d in body["documents"]) == ["alice_notes.txt", "alice_report.txt"]
        _, body = run("list_documents", {"filename_contains": "REPORT"}, a, db)
        assert [d["filename"] for d in body["documents"]] == ["alice_report.txt"]
        _, body = run("list_documents", {"filename_contains": "%"}, a, db)  # wildcard matched literally
        assert body["total_matches"] == 0
        _, body = run("list_documents", {"status": "failed"}, a, db)
        assert body["documents"] == []
        _, body = run("list_documents", {"limit": 1}, a, db)
        assert body["returned"] == 1 and body["total_matches"] == 2


def test_search_conversations_is_scoped_and_skips_current_session(client, alice, bob, session_factory):
    s1 = client.post(CHAT, json={"title": "Pandas talk"}, headers=alice).json()["id"]
    s2 = client.post(CHAT, json={"title": "Current"}, headers=alice).json()["id"]
    sb = client.post(CHAT, json={"title": "Bob private"}, headers=bob).json()["id"]
    client.post(f"{CHAT}/{s1}/messages", json={"content": "I love the giant panda bear"}, headers=alice)
    client.post(f"{CHAT}/{s2}/messages", json={"content": "panda again here"}, headers=alice)
    client.post(f"{CHAT}/{sb}/messages", json={"content": "bob's panda secret"}, headers=bob)
    with session_factory() as db:
        a = user_by_email(db, "alice@example.com")
        _, body = run("search_conversations", {"query": "PANDA"}, a, db, session_id=uuid.UUID(s2))
        assert [(m["session_title"], m["snippet"]) for m in body["matches"]] == [
            ("Pandas talk", "I love the giant panda bear")
        ]
        outcome, _ = run("search_conversations", {"query": " "}, a, db)
        assert outcome.error_code == "invalid_arguments"


# --- the agent loop through /ask --------------------------------------------------


def new_session(client, headers):
    return client.post(CHAT, json={"title": "Tools test"}, headers=headers).json()["id"]


def test_ask_runs_tool_and_feeds_result_back(client, alice, fake_llm, session_factory):
    fake_llm.script([call("get_current_datetime", {"timezone": "UTC"})], "Today is the day.")
    sid = new_session(client, alice)
    body = client.post(f"{CHAT}/{sid}/ask", json={"content": "What day is it?"}, headers=alice).json()

    assert body["assistant_message"]["content"] == "Today is the day."
    assert body["tool_calls"] == [{"name": "get_current_datetime", "ok": True, "error_code": None,
                                   "latency_ms": body["tool_calls"][0]["latency_ms"]}]
    assert body["usage"]["llm_calls"] == 2

    first, second = fake_llm.calls
    assert set(first["tools"]) == {
        "get_current_datetime", "calculate", "list_documents", "search_conversations", "search_documents"
    }
    assistant_turn, tool_turn = second["messages"][-2:]
    assert assistant_turn.role == "assistant" and assistant_turn.tool_calls[0].name == "get_current_datetime"
    assert tool_turn.role == "tool" and tool_turn.tool_call_id == "c1"
    assert "datetime" in json.loads(tool_turn.content)

    # Only the user question and final answer are stored as messages...
    stored = client.get(f"{CHAT}/{sid}/messages", headers=alice).json()
    assert [m["role"] for m in stored] == ["user", "assistant"]
    # ...and the tool call is audited against the reply.
    with session_factory() as db:
        inv = db.scalars(select(ToolInvocation)).one()
    assert (inv.tool_name, inv.status.value, inv.message_id) == ("get_current_datetime", "success",
                                                                  body["assistant_message"]["id"])

    usage = client.get("/api/v1/usage", headers=alice).json()
    assert usage["requests"] == 2
    assert usage["tools"] == [{"tool": "get_current_datetime", "calls": 1, "failed_calls": 0,
                               "avg_latency_ms": usage["tools"][0]["avg_latency_ms"]}]


def test_invalid_tool_call_is_reported_to_model_which_can_recover(client, alice, fake_llm):
    fake_llm.script(
        [call("list_documents", {"limit": 500})],
        [call("list_documents", {"limit": 5}, id="c2")],
        "You have no documents.",
    )
    sid = new_session(client, alice)
    body = client.post(f"{CHAT}/{sid}/ask", json={"content": "My docs?"}, headers=alice).json()
    assert [(t["name"], t["ok"], t["error_code"]) for t in body["tool_calls"]] == [
        ("list_documents", False, "invalid_arguments"), ("list_documents", True, None),
    ]
    error_seen_by_model = json.loads(fake_llm.calls[1]["messages"][-1].content)
    assert error_seen_by_model["details"][0]["field"] == "limit"


def test_tool_rounds_are_capped_then_answer_is_forced(client, alice, fake_llm, monkeypatch):
    from app.core.Config import get_settings

    monkeypatch.setattr(get_settings(), "llm_max_tool_rounds", 2)
    dt = call("get_current_datetime")
    fake_llm.script([dt], [dt], "Final answer.")
    sid = new_session(client, alice)
    body = client.post(f"{CHAT}/{sid}/ask", json={"content": "loop"}, headers=alice).json()
    assert body["assistant_message"]["content"] == "Final answer."
    assert [c["tool_choice"] for c in fake_llm.calls] == ["auto", "auto", "none"]
    assert len(body["tool_calls"]) == 2


def test_too_many_calls_in_one_round_are_rejected(client, alice, fake_llm, monkeypatch):
    from app.core.Config import get_settings

    monkeypatch.setattr(get_settings(), "llm_max_tool_calls_per_round", 2)
    fake_llm.script([call("get_current_datetime", id=f"c{i}") for i in range(3)], "Done.")
    sid = new_session(client, alice)
    body = client.post(f"{CHAT}/{sid}/ask", json={"content": "many"}, headers=alice).json()
    assert [t["error_code"] for t in body["tool_calls"]] == [None, None, "too_many_tool_calls"]
    # Every requested call still gets an answer, as the API protocol requires.
    assert [m.tool_call_id for m in fake_llm.calls[1]["messages"] if m.role == "tool"] == ["c0", "c1", "c2"]


def test_failure_after_tool_use_stores_no_messages_but_audits_calls(client, alice, fake_llm, session_factory):
    fake_llm.script([call("get_current_datetime")], LLMUnavailableError())
    sid = new_session(client, alice)
    assert client.post(f"{CHAT}/{sid}/ask", json={"content": "x"}, headers=alice).status_code == 503
    assert client.get(f"{CHAT}/{sid}/messages", headers=alice).json() == []
    with session_factory() as db:
        inv = db.scalars(select(ToolInvocation)).one()
    assert inv.message_id is None and inv.status.value == "success"
    usage = client.get("/api/v1/usage", headers=alice).json()
    assert (usage["requests"], usage["failed_requests"]) == (2, 1)


def test_tool_cannot_reach_other_users_data_through_ask(client, alice, bob, fake_llm):
    client.post("/api/v1/documents/upload", files={"file": ("bob_secret.txt", b"secret")}, headers=bob)
    fake_llm.script([call("list_documents", {"filename_contains": "secret"})], "None found.")
    sid = new_session(client, alice)
    client.post(f"{CHAT}/{sid}/ask", json={"content": "find secret docs"}, headers=alice)
    tool_result = json.loads(fake_llm.calls[1]["messages"][-1].content)
    assert tool_result == {"total_matches": 0, "returned": 0, "documents": []}


def test_tools_disabled_sends_no_tools(client, alice, fake_llm):
    from app.api.Dependencies import get_tool_registry
    from app.main import app

    app.dependency_overrides[get_tool_registry] = lambda: None
    sid = new_session(client, alice)
    assert client.post(f"{CHAT}/{sid}/ask", json={"content": "hi"}, headers=alice).status_code == 200
    assert fake_llm.calls[0]["tools"] == []
