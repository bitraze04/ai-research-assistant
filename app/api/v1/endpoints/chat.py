import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.dependencies.auth import CurrentUser, DbSession
from app.schemas.chat import ChatSessionCreate, ChatSessionDetail, ChatSessionRead, MessageCreate, MessageRead
from app.schemas.common import Pagination, pagination_params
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


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(session_id: uuid.UUID, user: CurrentUser, db: DbSession) -> Response:
    """Permanently delete a session and its messages."""
    ChatService(db).delete_session(user, session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{session_id}/messages", response_model=MessageRead, status_code=status.HTTP_201_CREATED)
def add_message(session_id: uuid.UUID, data: MessageCreate, user: CurrentUser, db: DbSession):
    return ChatService(db).add_user_message(user, session_id, data)


@router.get("/{session_id}/messages", response_model=list[MessageRead])
def list_messages(session_id: uuid.UUID, user: CurrentUser, db: DbSession, page: Page):
    """List messages in chronological order."""
    return ChatService(db).list_messages(user, session_id, page.limit, page.offset)
