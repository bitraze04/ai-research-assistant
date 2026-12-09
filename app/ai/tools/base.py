"""Building blocks for tools the model can call."""

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.ai.llm.base import ToolSpec
from app.models.user import User


@dataclass(frozen=True)
class ToolContext:
    """Who a tool runs for. Tools must scope every data access to `user`:
    the model chooses the arguments, never whose data is read."""

    db: Session
    user: User
    session_id: uuid.UUID | None = None


class ToolError(Exception):
    """An expected failure whose message is safe to show the model
    (e.g. "Unknown timezone"). Unexpected exceptions are hidden from it."""


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    args_model: type[BaseModel]
    handler: Callable[[ToolContext, Any], Any]
    # Tools with side effects (writes, external actions) are refused unless
    # the registry explicitly allows them. Every Phase 3 tool is read-only.
    read_only: bool = True

    def spec(self) -> ToolSpec:
        schema = self.args_model.model_json_schema()
        schema.pop("title", None)
        return ToolSpec(name=self.name, description=self.description, parameters=schema)


@dataclass(frozen=True)
class ToolOutcome:
    call_id: str
    name: str
    ok: bool
    content: str  # JSON text returned to the model
    error_code: str | None = None
    latency_ms: int = 0
