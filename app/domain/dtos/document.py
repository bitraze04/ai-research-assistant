import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enum.document_status import DocumentStatus


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    filename: str
    content_type: str
    file_size: int
    status: DocumentStatus
    error_message: str | None = Field(description="Why processing failed (status `failed` only).")
    page_count: int | None = Field(description="Number of pages (PDF only).")
    chunk_count: int = Field(description="Number of searchable passages.")
    created_at: datetime
    updated_at: datetime
    processed_at: datetime | None
