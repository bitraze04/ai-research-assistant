import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.ai.llm.base import LLMProvider
from app.ai.tools.registry import ToolRegistry
from app.dependencies.auth import CurrentUser, DbSession
from app.dependencies.llm import get_llm_provider, get_tool_registry
from app.schemas.chat import (
    AskResponse,
    ChatSessionCreate,
    ChatSessionDetail,
    ChatSessionRead,
    ChatSessionUpdate,
    MessageCreate,
    MessageRead,
)
from app.schemas.common import Pagination, pagination_params
from app.services.assistant_service import AssistantService
from app.services.chat_service import ChatService

router = APIRouter(prefix="/chat/sessions", tags=["chat"])

Page = Annotated[Pagination, Depends(pagination_params)]


@router.post("", response_model=ChatSessionRead, status_code=status.HTTP_201_CREATED)
def create_session(data: ChatSessionCreate, user: CurrentUser, db: DbSession):
    return ChatService(db).create_session(user, data)


@router.get("", response_model=list[ChatSessionRead])
def list_sessions(user: CurrentUser, db: DbSession, page: Page):
    """List the current user's sessions, most recently active first."""
    return ChatService(db).list_sessions(user, page.limit, page.offset)


@router.get("/{session_id}", response_model=ChatSessionDetail)
def get_session(session_id: uuid.UUID, user: CurrentUser, db: DbSession):
    """Retrieve a session with all of its messages."""
    return ChatService(db).get_session(user, session_id)


@router.patch("/{session_id}", response_model=ChatSessionRead)
def rename_session(session_id: uuid.UUID, data: ChatSessionUpdate, user: CurrentUser, db: DbSession):
    """Rename a session."""
    return ChatService(db).rename_session(user, session_id, data)


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(session_id: uuid.UUID, user: CurrentUser, db: DbSession) -> Response:
    """Permanently delete a session and its messages."""
    ChatService(db).delete_session(user, session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{session_id}/messages", response_model=MessageRead, status_code=status.HTTP_201_CREATED)
def add_message(session_id: uuid.UUID, data: MessageCreate, user: CurrentUser, db: DbSession):
    """Store a user message without asking the model (use `/ask` for a reply)."""
    return ChatService(db).add_user_message(user, session_id, data)


@router.post(
    "/{session_id}/ask",
    response_model=AskResponse,
    responses={
        429: {"description": "LLM provider rate limit reached (see Retry-After)."},
        502: {"description": "The model returned an unusable response."},
        503: {"description": "LLM not configured or temporarily unavailable."},
    },
)
def ask(
    session_id: uuid.UUID,
    data: MessageCreate,
    user: CurrentUser,
    db: DbSession,
    provider: Annotated[LLMProvider, Depends(get_llm_provider)],
    tools: Annotated[ToolRegistry | None, Depends(get_tool_registry)],
):
    """Send a message and get the assistant's reply.

    The model may call read-only tools (current date/time, your document list,
    search of your past conversations) before answering; `tool_calls` in the
    response lists them. Both messages are saved only if the model succeeds; on
    any error nothing is stored, so the request can be retried. The first
    exchange in a session with the default title also generates a title.
    """
    return AssistantService(db, provider, tools).ask(user, session_id, data)


@router.get("/{session_id}/messages", response_model=list[MessageRead])
def list_messages(session_id: uuid.UUID, user: CurrentUser, db: DbSession, page: Page):
    """List messages in chronological order."""
    return ChatService(db).list_messages(user, session_id, page.limit, page.offset)
