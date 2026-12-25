"""Read-only tools: the date, arithmetic and the current user's own data."""

from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, Field, field_validator

from app.application.tools.base import Tool, ToolContext, ToolError
from app.application.tools.calculator import CALCULATE
from app.domain.enum.document_status import DocumentStatus

SNIPPET_RADIUS = 150

# --- get_current_datetime -------------------------------------------------------


class DatetimeArgs(BaseModel):
    timezone: str = Field(default="UTC", max_length=64, description="IANA timezone name, e.g. 'Europe/London'.")


def get_current_datetime(ctx: ToolContext, args: DatetimeArgs) -> dict:
    try:
        tz = ZoneInfo(args.timezone)
    except (ZoneInfoNotFoundError, ValueError):
        raise ToolError(f"Unknown timezone '{args.timezone}'. Use an IANA name such as 'Asia/Kolkata'.") from None
    now = datetime.now(tz)
    return {"timezone": args.timezone, "datetime": now.isoformat(timespec="seconds"), "weekday": now.strftime("%A")}


# --- list_documents ---------------------------------------------------------------


class ListDocumentsArgs(BaseModel):
    filename_contains: str | None = Field(
        default=None, max_length=200, description="Only documents whose filename contains this text."
    )
    status: Literal["pending", "processing", "ready", "failed"] | None = Field(
        default=None, description="Only documents with this processing status."
    )
    limit: int = Field(default=20, ge=1, le=50)

    @field_validator("filename_contains")
    @classmethod
    def blank_is_none(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None


def list_documents(ctx: ToolContext, args: ListDocumentsArgs) -> dict:
    documents, total = ctx.documents.search_for_user(
        ctx.user.id,
        filename_contains=args.filename_contains,
        status=DocumentStatus(args.status) if args.status else None,
        limit=args.limit,
    )
    return {
        "total_matches": total,
        "returned": len(documents),
        "documents": [
            {
                "id": str(d.id),
                "filename": d.filename,
                "content_type": d.content_type,
                "size_bytes": d.file_size,
                "pages": d.page_count,
                "status": d.status.value,
                "uploaded_at": d.created_at.isoformat(timespec="seconds"),
            }
            for d in documents
        ],
    }


# --- search_conversations --------------------------------------------------------


class SearchConversationsArgs(BaseModel):
    query: str = Field(min_length=2, max_length=200, description="Text to look for (case-insensitive).")
    limit: int = Field(default=10, ge=1, le=20)

    @field_validator("query")
    @classmethod
    def strip(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Query must be at least 2 non-space characters.")
        return value


def _snippet(text: str, query: str) -> str:
    index = text.lower().find(query.lower())
    if index < 0:
        return text[: SNIPPET_RADIUS * 2]
    start, end = max(index - SNIPPET_RADIUS, 0), index + len(query) + SNIPPET_RADIUS
    return ("…" if start else "") + text[start:end] + ("…" if end < len(text) else "")


def search_conversations(ctx: ToolContext, args: SearchConversationsArgs) -> dict:
    matches = ctx.chats.search_messages_for_user(
        ctx.user.id, args.query, limit=args.limit, exclude_session_id=ctx.session_id
    )
    return {
        "returned": len(matches),
        "matches": [
            {
                "session_id": str(session.id),
                "session_title": session.title,
                "role": message.role.value,
                "snippet": _snippet(message.content, args.query),
                "sent_at": message.created_at.isoformat(timespec="seconds"),
            }
            for message, session in matches
        ],
    }


BUILTIN_TOOLS = [
    Tool(
        name="get_current_datetime",
        description="Get the current date, time and weekday. Use for any question about 'today', 'now' or dates.",
        args_model=DatetimeArgs,
        handler=get_current_datetime,
    ),
    CALCULATE,
    Tool(
        name="list_documents",
        description=(
            "List the user's uploaded documents (filename, type, size, pages, status, upload time, id). "
            "Can filter by text in the filename and by status. Only 'ready' documents can be searched. "
            "To read what documents say, use search_documents."
        ),
        args_model=ListDocumentsArgs,
        handler=list_documents,
    ),
    Tool(
        name="search_conversations",
        description=(
            "Search the user's previous conversations (other than the current one) for messages containing "
            "some text. Returns matching snippets with the conversation title. Use when the user refers to "
            "something discussed before."
        ),
        args_model=SearchConversationsArgs,
        handler=search_conversations,
    ),
]
