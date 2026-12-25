import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.api.Dependencies import get_assistant_service, get_chat_service, pagination_params
from app.application.interfaces.assistant_service import IAssistantService
from app.application.interfaces.chat_service import IChatService
from app.domain.dtos.chat import (
    AskResponse,
    ChatSessionCreate,
    ChatSessionDetail,
    ChatSessionRead,
    ChatSessionUpdate,
    MessageCreate,
    MessageRead,
)
from app.domain.dtos.common import Pagination
from app.middleware.AuthMiddleware import CurrentUser

router = APIRouter(prefix="/chat/sessions", tags=["chat"])

Service = Annotated[IChatService, Depends(get_chat_service)]
Page = Annotated[Pagination, Depends(pagination_params)]


@router.post("", response_model=ChatSessionRead, status_code=status.HTTP_201_CREATED)
def create_session(data: ChatSessionCreate, user: CurrentUser, service: Service):
    return service.create_session(user, data)


@router.get("", response_model=list[ChatSessionRead])
def list_sessions(user: CurrentUser, service: Service, page: Page):
    """List the current user's sessions, most recently active first."""
    return service.list_sessions(user, page.limit, page.offset)


@router.get("/{session_id}", response_model=ChatSessionDetail)
def get_session(session_id: uuid.UUID, user: CurrentUser, service: Service):
    """Retrieve a session with all of its messages."""
    return service.get_session(user, session_id)


@router.patch("/{session_id}", response_model=ChatSessionRead)
def rename_session(session_id: uuid.UUID, data: ChatSessionUpdate, user: CurrentUser, service: Service):
    """Rename a session."""
    return service.rename_session(user, session_id, data)


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(session_id: uuid.UUID, user: CurrentUser, service: Service) -> Response:
    """Permanently delete a session and its messages."""
    service.delete_session(user, session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{session_id}/messages", response_model=MessageRead, status_code=status.HTTP_201_CREATED)
def add_message(session_id: uuid.UUID, data: MessageCreate, user: CurrentUser, service: Service):
    """Store a user message without asking the model (use `/ask` for a reply)."""
    return service.add_user_message(user, session_id, data)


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
    assistant: Annotated[IAssistantService, Depends(get_assistant_service)],
):
    """Send a message and get the assistant's reply.

    The model may call read-only tools (current date/time, search of your
    documents and past conversations) before answering; `tool_calls` in the
    response lists them. Cited document passages appear as `[S1]` in the reply
    and are described in its `citations`. Both messages are saved only if the model succeeds; on
    any error nothing is stored, so the request can be retried. The first
    exchange in a session with the default title also generates a title.
    """
    return assistant.ask(user, session_id, data)


@router.get("/{session_id}/messages", response_model=list[MessageRead])
def list_messages(session_id: uuid.UUID, user: CurrentUser, service: Service, page: Page):
    """List messages in chronological order."""
    return service.list_messages(user, session_id, page.limit, page.offset)
