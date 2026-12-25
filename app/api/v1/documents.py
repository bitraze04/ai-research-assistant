import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Response, UploadFile, status
from fastapi.responses import FileResponse

from app.api.Dependencies import get_document_service, get_ingestion_queue, pagination_params
from app.application.interfaces.document_service import IDocumentService
from app.application.interfaces.ingestion_service import IIngestionQueue
from app.domain.dtos.common import Pagination
from app.domain.dtos.document import DocumentRead
from app.middleware.AuthMiddleware import CurrentUser

router = APIRouter(prefix="/documents", tags=["documents"])

Service = Annotated[IDocumentService, Depends(get_document_service)]
Page = Annotated[Pagination, Depends(pagination_params)]
Queue = Annotated[IIngestionQueue, Depends(get_ingestion_queue)]


@router.post(
    "/upload",
    response_model=DocumentRead,
    status_code=status.HTTP_201_CREATED,
    responses={
        409: {"description": "You already uploaded this exact file."},
        413: {"description": "The file is too large."},
        415: {"description": "Not a PDF, DOCX, TXT or Markdown file."},
    },
)
def upload_document(user: CurrentUser, service: Service, queue: Queue, file: Annotated[UploadFile, File()]):
    """Upload a PDF, DOCX, TXT or Markdown file.

    The file is indexed in the background: poll the document until its status
    is `ready` (searchable by the assistant) or `failed` (see `error_message`).
    """
    document = service.upload(user, file.file, file.filename)
    queue.submit(document.id)
    return document


@router.get("", response_model=list[DocumentRead])
def list_documents(user: CurrentUser, service: Service, page: Page):
    """List documents, newest first."""
    return service.list(user, page.limit, page.offset)


@router.get("/{document_id}", response_model=DocumentRead)
def get_document(document_id: uuid.UUID, user: CurrentUser, service: Service):
    return service.get(user, document_id)


@router.get("/{document_id}/file", response_class=FileResponse)
def download_document(document_id: uuid.UUID, user: CurrentUser, service: Service):
    """Download the original file."""
    document, path = service.file_path(user, document_id)
    return FileResponse(
        path,
        media_type=document.content_type,
        filename=document.filename,
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"},
    )


@router.post("/{document_id}/reprocess", response_model=DocumentRead, status_code=status.HTTP_202_ACCEPTED)
def reprocess_document(document_id: uuid.UUID, user: CurrentUser, service: Service, queue: Queue):
    """Index a `failed` or `ready` document again."""
    document = service.reprocess(user, document_id)
    queue.submit(document.id)
    return document


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: uuid.UUID, user: CurrentUser, service: Service) -> Response:
    """Permanently delete a document and its file."""
    service.delete(user, document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
