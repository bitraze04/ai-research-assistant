from app.domain.dtos.retrieval import RetrievedPassage
from app.domain.entities.document_chunk import DocumentChunk


def to_retrieved_passage(chunk: DocumentChunk, filename: str) -> RetrievedPassage:
    return RetrievedPassage(
        chunk_id=chunk.id,
        document_id=chunk.document_id,
        filename=filename,
        content=chunk.content,
        heading=chunk.heading,
        page_start=chunk.page_start,
        page_end=chunk.page_end,
    )
