import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.dependencies.auth import CurrentUser, DbSession
from app.schemas.common import Pagination, pagination_params
from app.schemas.document import DocumentCreate, DocumentRead
from app.services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["documents"])

Page = Annotated[Pagination, Depends(pagination_params)]


@router.post("", response_model=DocumentRead, status_code=status.HTTP_201_CREATED)
def create_document(data: DocumentCreate, user: CurrentUser, db: DbSession):
    """Register document metadata. The file itself is uploaded in a later phase."""
    return DocumentService(db).create(user, data)


@router.get("", response_model=list[DocumentRead])
def list_documents(user: CurrentUser, db: DbSession, page: Page):
    return DocumentService(db).list(user, page.limit, page.offset)


@router.get("/{document_id}", response_model=DocumentRead)
def get_document(document_id: uuid.UUID, user: CurrentUser, db: DbSession):
    return DocumentService(db).get(user, document_id)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: uuid.UUID, user: CurrentUser, db: DbSession) -> Response:
    DocumentService(db).delete(user, document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
