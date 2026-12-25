"""Building blocks for tools the model can call."""

import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel

from app.application.rag.citations import SourceCollector
from app.domain.entities.user import User
from app.domain.interfaces.chat_repository import IChatRepository
from app.domain.interfaces.chunk_repository import IChunkRepository
from app.domain.interfaces.document_repository import IDocumentRepository
from app.domain.interfaces.llm_provider import ToolSpec


@dataclass(frozen=True)
class ToolContext:
    """Who a tool runs for. Tools must scope every data access to `user`:
    the model chooses the arguments, never whose data is read."""

    user: User
    chats: IChatRepository
    documents: IDocumentRepository
    chunks: IChunkRepository
    session_id: uuid.UUID | None = None
    # Document passages shown to the model this turn, for citations.
    sources: SourceCollector = field(default_factory=SourceCollector)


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
    # the registry explicitly allows them. Every built-in tool is read-only.
    read_only: bool = True
    # Longer results are cut off, to protect the model's context window.
    max_result_chars: int = 6000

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
