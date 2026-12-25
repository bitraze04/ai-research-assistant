import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.enum.message_role import MessageRole

DEFAULT_SESSION_TITLE = "New conversation"


def _clean_title(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("Title must not be blank.")
    return value


class ChatSessionCreate(BaseModel):
    title: str = Field(default=DEFAULT_SESSION_TITLE, min_length=1, max_length=255)

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        return _clean_title(value)


class ChatSessionUpdate(BaseModel):
    """Rename a session. `title` is required (blank titles are rejected)."""

    title: str = Field(min_length=1, max_length=255)

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        return _clean_title(value)


class ChatSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime


class MessageCreate(BaseModel):
    """A message sent by the user. Assistant messages are created by the backend (Phase 2+)."""

    content: str = Field(min_length=1, max_length=32_000)

    @field_validator("content")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Content must not be blank.")
        return value


class ToolCallSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    ok: bool
    error_code: str | None
    latency_ms: int


class CitationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    marker: int = Field(description="Marker 1 appears in the message text as `[S1]`.")
    document_id: uuid.UUID | None = Field(description="Null once the document has been deleted.")
    filename: str
    heading: str | None
    page_start: int | None
    page_end: int | None
    snippet: str = Field(description="The cited passage (empty once the document has been deleted).")


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: uuid.UUID
    role: MessageRole
    content: str
    created_at: datetime
    tool_calls: list[ToolCallSummary] = Field(
        default_factory=list,
        validation_alias="tool_invocations",
        description="Tools the model used to write this message, in order (assistant messages only).",
    )
    citations: list[CitationRead] = Field(
        default_factory=list, description="Document passages this message cites (assistant messages only)."
    )


class ChatSessionDetail(ChatSessionRead):
    messages: list[MessageRead]


class CallUsage(BaseModel):
    """Totals across every model call made to produce the reply."""

    model: str
    llm_calls: int
    input_tokens: int
    output_tokens: int
    latency_ms: int


class AskResponse(BaseModel):
    user_message: MessageRead
    assistant_message: MessageRead
    session_title: str
    truncated: bool = Field(description="True if the reply was cut off at the output token limit.")
    tool_calls: list[ToolCallSummary] = Field(description="Tools the model used, in order.")
    usage: CallUsage


class GeneratedTitle(BaseModel):
    """Structured output schema for automatic session titles."""

    title: str = Field(min_length=1, max_length=120)

    @field_validator("title")
    @classmethod
    def clean(cls, value: str) -> str:
        value = value.strip().strip("\"'").rstrip(".!?:;").strip()
        if not value:
            raise ValueError("Title must not be blank.")
        return value
