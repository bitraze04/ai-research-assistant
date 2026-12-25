"""Search the contents of the user's documents."""

import uuid

from pydantic import BaseModel, Field, field_validator

from app.application.rag.retrieval import Retriever
from app.application.tools.base import Tool, ToolContext, ToolError
from app.domain.dtos.retrieval import RetrievedPassage
from app.domain.exceptions.documents import EmbeddingError


class SearchDocumentsArgs(BaseModel):
    query: str = Field(
        min_length=2, max_length=400, description="What to look for: a full question or a descriptive phrase."
    )
    document_ids: list[uuid.UUID] | None = Field(
        default=None,
        max_length=20,
        description="Search only these documents (ids from list_documents). Omit to search all of them.",
    )
    limit: int = Field(default=5, ge=1, le=6, description="Number of passages to return.")

    @field_validator("query")
    @classmethod
    def strip(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Query must be at least 2 non-space characters.")
        return value


def _location(passage: RetrievedPassage) -> dict:
    location: dict = {}
    if passage.page_start is not None:
        same = passage.page_start == passage.page_end
        location["page"] = str(passage.page_start) if same else f"{passage.page_start}-{passage.page_end}"
    if passage.heading:
        location["section"] = passage.heading
    return location


def search_documents_tool(retriever: Retriever) -> Tool:
    def search_documents(ctx: ToolContext, args: SearchDocumentsArgs) -> dict:
        try:
            passages = retriever.search(
                ctx.chunks, ctx.user.id, args.query, limit=args.limit, document_ids=args.document_ids
            )
        except EmbeddingError as exc:
            raise ToolError(f"Document search is unavailable. {exc}") from exc
        if not passages:
            return {"passages": [], "note": "No matching passages. The user may have no processed documents."}
        already_shown = len(ctx.sources.passages)
        result: dict = {
            "passages": [
                {"label": ctx.sources.label(p), "document": p.filename, **_location(p), "text": p.content}
                for p in passages
            ]
        }
        if len(ctx.sources.passages) == already_shown:
            # Models otherwise keep rephrasing a search that has nothing more to give.
            result["note"] = "You have already seen all of these passages. Searching again is unlikely to help."
        return result

    return Tool(
        name="search_documents",
        description=(
            "Search the text of the user's uploaded documents by meaning and keywords. Returns the most relevant "
            "passages, each with a label to cite. Use for any question the documents might answer."
        ),
        args_model=SearchDocumentsArgs,
        handler=search_documents,
        max_result_chars=14_000,
    )
