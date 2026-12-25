import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class RetrievedPassage:
    chunk_id: int
    document_id: uuid.UUID
    filename: str
    content: str
    heading: str | None
    page_start: int | None
    page_end: int | None
