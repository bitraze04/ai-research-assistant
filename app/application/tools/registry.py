"""The allowlist of tools and the only code path that executes them."""

import json
import logging
import re
import time
from collections.abc import Iterable

from pydantic import ValidationError

from app.application.tools.base import Tool, ToolContext, ToolError, ToolOutcome
from app.domain.interfaces.llm_provider import ToolCall, ToolSpec

logger = logging.getLogger(__name__)

TOOL_NAME = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class ToolRegistry:
    def __init__(self, tools: Iterable[Tool], *, allow_side_effects: bool = False):
        self._tools: dict[str, Tool] = {}
        for tool in tools:
            if not TOOL_NAME.match(tool.name):
                raise ValueError(f"Invalid tool name: {tool.name!r}")
            if tool.name in self._tools:
                raise ValueError(f"Duplicate tool name: {tool.name!r}")
            self._tools[tool.name] = tool
        self._allow_side_effects = allow_side_effects

    @property
    def names(self) -> list[str]:
        return list(self._tools)

    def specs(self) -> list[ToolSpec]:
        return [tool.spec() for tool in self._tools.values()]

    def execute(self, call: ToolCall, ctx: ToolContext) -> ToolOutcome:
        """Validate and run one tool call. Never raises: every failure becomes
        an error result the model can read and react to."""
        started = time.perf_counter()
        tool = self._tools.get(call.name)

        def done(ok: bool, payload: object, error_code: str | None = None) -> ToolOutcome:
            return ToolOutcome(
                call_id=call.id,
                name=call.name,
                ok=ok,
                content=_serialize(payload, tool.max_result_chars if tool else Tool.max_result_chars),
                error_code=error_code,
                latency_ms=int((time.perf_counter() - started) * 1000),
            )

        if tool is None:
            return done(False, {"error": f"Unknown tool '{call.name}'. Available tools: {', '.join(self._tools)}."},
                        "unknown_tool")
        if not tool.read_only and not self._allow_side_effects:
            return done(False, {"error": f"Tool '{call.name}' is not permitted here."}, "permission_denied")

        try:
            raw = json.loads(call.arguments or "{}")
        except json.JSONDecodeError:
            return done(False, {"error": "Arguments must be a JSON object."}, "invalid_arguments")
        if not isinstance(raw, dict):
            return done(False, {"error": "Arguments must be a JSON object."}, "invalid_arguments")
        try:
            args = tool.args_model.model_validate(raw)
        except ValidationError as exc:
            problems = [
                {"field": ".".join(str(p) for p in err["loc"]) or "(root)", "problem": err["msg"]}
                for err in exc.errors()
            ]
            return done(False, {"error": "Invalid arguments.", "details": problems}, "invalid_arguments")

        try:
            result = tool.handler(ctx, args)
        except ToolError as exc:
            return done(False, {"error": str(exc)}, "tool_error")
        except Exception:
            # Never expose internals (SQL, stack traces) to the model. Arguments
            # are not logged: they can contain the user's private text.
            logger.exception("Tool %s failed", call.name)
            return done(False, {"error": "The tool failed unexpectedly."}, "tool_failed")
        return done(True, result)

    def reject(self, call: ToolCall, error_code: str, message: str) -> ToolOutcome:
        """Answer a call without running it (e.g. over the per-turn call limit)."""
        return ToolOutcome(call_id=call.id, name=call.name, ok=False, content=_serialize({"error": message}),
                           error_code=error_code)


def _serialize(payload: object, max_chars: int = Tool.max_result_chars) -> str:
    text = json.dumps(payload, default=str, ensure_ascii=False)
    if len(text) > max_chars:
        text = json.dumps(
            {"truncated": True, "note": "Result was too long and was cut off.", "partial": text[:max_chars]},
            ensure_ascii=False,
        )
    return text
