import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.document import DocumentStatus

# Content types accepted for the planned PDF / DOCX / TXT support.
ALLOWED_CONTENT_TYPES: dict[str, tuple[str, ...]] = {
    "application/pdf": (".pdf",),
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": (".docx",),
    "text/plain": (".txt",),
}


class DocumentCreate(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    content_type: str
    file_size: int = Field(gt=0, description="File size in bytes.")

    @field_validator("filename")
    @classmethod
    def safe_filename(cls, value: str) -> str:
        value = value.strip()
        if not value or value in {".", ".."}:
            raise ValueError("Filename must not be blank.")
        if any(ch in value for ch in ("/", "\\", "\x00")):
            raise ValueError("Filename must not contain path separators or null bytes.")
        return value

    @field_validator("content_type")
    @classmethod
    def allowed_content_type(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in ALLOWED_CONTENT_TYPES:
            raise ValueError(f"Unsupported content type. Allowed: {', '.join(ALLOWED_CONTENT_TYPES)}.")
        return value

    @model_validator(mode="after")
    def extension_matches_type(self) -> "DocumentCreate":
        extensions = ALLOWED_CONTENT_TYPES[self.content_type]
        if not self.filename.lower().endswith(extensions):
            raise ValueError(f"Filename extension must be one of {', '.join(extensions)} for {self.content_type}.")
        return self


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    filename: str
    content_type: str
    file_size: int
    status: DocumentStatus
    created_at: datetime
    updated_at: datetime
