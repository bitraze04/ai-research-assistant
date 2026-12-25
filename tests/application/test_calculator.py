import json
import time

import pytest

from app.application.tools.base import ToolContext
from app.application.tools.calculator import CALCULATE
from app.application.tools.registry import ToolRegistry
from app.domain.interfaces.llm_provider import ToolCall

CTX = ToolContext(user=None, chats=None, documents=None, chunks=None)


def calculate(expression, **args):
    call = ToolCall(id="c", name="calculate", arguments=json.dumps({"expression": expression, **args}))
    outcome = ToolRegistry([CALCULATE]).execute(call, CTX)
    return outcome, json.loads(outcome.content)


@pytest.mark.parametrize(
    "expression,args,expected",
    [
        ("315335647/33254", {"decimals": 2}, "9482.64"),
        ("0.1 + 0.2", {}, "0.3"),
        ("1/3*3", {}, "1"),
        ("2 + 3 * 4 - (1 - 5)", {}, "18"),
        ("2^10", {}, "1024"),
        ("-2 ** 2", {}, "-4"),
        ("6 × 7 ÷ 2 − 1", {}, "20"),
        ("2**100", {}, "1267650600228229401496703205376"),
        ("-7 // 2", {}, "-4"),
        ("-7 % 3", {}, "2"),
        ("2.5", {"decimals": 0}, "3"),
        ("5", {"decimals": 2}, "5.00"),
        ("1200 * 1.18", {}, "1416"),
        ("100", {}, "100"),
        ("sqrt(144) + abs(-3)", {}, "15"),
        ("sin(pi)", {}, "0"),
        ("ln(e)", {}, "1"),
        ("5 - 5", {}, "0"),
    ],
)
def test_calculates(expression, args, expected):
    outcome, body = calculate(expression, **args)
    assert outcome.ok, body
    assert body["result"] == expected


@pytest.mark.parametrize(
    "expression",
    [
        "1/0", "0/0", "5 % 0", "sqrt(-1)", "ln(-1)", "1 +", "", "1,000 + 1", "x + 1", "True + 1", "'a' * 3", "1j",
        "[1][0]", "(1).real", "sqrt(1, 2)", "9**9**9**9", "exp(10**10)", "sin(10**400)",
        "__import__('os').system('echo hi')", "open('/etc/passwd')", "(lambda: 1)()", "(" * 150 + "1" + ")" * 149,
    ],
)
def test_refuses_without_crashing(expression):
    started = time.perf_counter()
    outcome, _ = calculate(expression)
    assert not outcome.ok
    assert outcome.error_code in {"tool_error", "invalid_arguments"}  # never "tool_failed", an unexpected crash
    assert time.perf_counter() - started < 1
