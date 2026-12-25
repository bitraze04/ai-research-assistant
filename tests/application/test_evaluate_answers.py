"""The scoring rules of scripts/evaluate_answers.py (no real model involved)."""

import json
from types import SimpleNamespace

import pytest

from app.domain.exceptions.llm import LLMRateLimitError, LLMResponseError
from app.domain.interfaces.llm_provider import ChatMessage
from app.infrastructure.llm.fake import FakeLLMProvider
from scripts import evaluate_answers as ev

DOCUMENT = {"kind": "document", "source": "a.txt", "evidence": "thirty  five Years", "must_include": ["35|thirty-five"]}


def reply(content, tools=("search_documents",), cited=("a.txt",)):
    return SimpleNamespace(
        assistant_message=SimpleNamespace(content=content, citations=[SimpleNamespace(filename=f) for f in cited]),
        tool_calls=[SimpleNamespace(name=t, ok=True) for t in tools],
    )


def test_the_labels_match_the_documents():
    cases = json.loads((ev.FOLDER / "answer_cases.json").read_text(encoding="utf-8"))
    ev.check_cases(cases)
    assert len({c["id"] for c in cases}) == len(cases) == 30


def test_wrong_labels_are_reported():
    with pytest.raises(SystemExit, match="x: evidence"):
        ev.check_cases([{**DOCUMENT, "id": "x", "source": "us_constitution.txt", "evidence": "not in there"}])
    with pytest.raises(SystemExit, match="y: 'treason'"):
        ev.check_cases([{"id": "y", "kind": "missing", "absent": ["treason"]}])


def test_code_checks():
    passages = ["a.txt: Age of thirty five Years"]
    assert all(ev.code_checks(DOCUMENT, reply("At least **thirty‑five** [S1]."), passages).values())
    assert ev.code_checks(DOCUMENT, reply("Forty.", tools=(), cited=("b.txt",)), []) == {
        "searched": False, "found_evidence": False, "cited_source": False, "has_facts": False,
    }
    calculation = {"kind": "calculation", "must_include": [r"9482\.64"]}
    for text in ("**9,482.64**", r"\(9{,}482.64\)", "9 482.64".replace(" ", "")):
        assert all(ev.code_checks(calculation, reply(text, tools=("calculate",)), []).values())


def test_collects_the_passages_the_model_saw_once():
    found = json.dumps({"passages": [{"document": "a.txt", "text": "one"}]})
    messages = [ChatMessage("user", "q"), ChatMessage("tool", found), ChatMessage("tool", found),
                ChatMessage("tool", '{"error": "x"}'), ChatMessage("tool", "[]")]
    assert ev.passages_in(messages) == ["a.txt: one"]


def test_judge_uses_only_the_metric_asked_for():
    llm = FakeLLMProvider()
    llm.script('{"reasoning": "Unsupported.", "passed": false}')
    verdict, _ = ev.judge(llm, "grounded", question="q", answer="a", passages="p")
    system, user = llm.calls[0]["messages"]
    assert not verdict.passed and "support" in system.content and "correctness" not in system.content
    assert "<Reference answer>" not in user.content


def test_summary_leaves_out_missing_verdicts():
    summary = ev.summarize([
        {"checks": {"searched": True, "correct": True}}, {"checks": {"searched": True, "correct": False}},
        {"checks": {"searched": False, "correct": None}},
    ])
    assert summary == {"searched": [2, 3], "correct": [1, 2], "all_checks": [1, 2]}


def test_waits_for_short_rate_limits_only():
    waits, outcomes = [], [LLMRateLimitError(retry_after="7"), LLMRateLimitError()]

    def action():
        if outcomes:
            raise outcomes.pop(0)
        return "ok"

    assert ev.patiently(action, wait=waits.append) == "ok"
    assert waits == [8, 31]
    with pytest.raises(ev.DailyLimitReached):
        ev.patiently(lambda: (_ for _ in ()).throw(LLMRateLimitError(retry_after="1800")), wait=waits.append)


def test_a_failed_reply_counts_as_a_failed_question(monkeypatch):
    def ask(*args):
        raise LLMResponseError("Bad tool call.")

    session = SimpleNamespace(id=1)
    monkeypatch.setattr(ev, "get_assistant_service", lambda *a: SimpleNamespace(ask=ask))
    monkeypatch.setattr(ev, "get_chat_service", lambda db: SimpleNamespace(create_session=lambda *a: session))
    for name in ("get_embedding_provider", "get_retriever", "get_tool_registry", "get_usage_service"):
        monkeypatch.setattr(ev, name, lambda *a: None)
    case = {"id": "x", "kind": "calculation", "question": "1 + 1?"}
    result = ev.run_case(None, None, None, None, case)
    assert result["checks"] == {"answered": False} and result["reasons"]["answered"] == "Bad tool call."
    assert ev.summarize([result]) == {"answered": [0, 1], "all_checks": [0, 1]}
