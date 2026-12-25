"""Builds services and repositories for the API. This is the only place that
decides which implementation stands behind each interface."""

from functools import lru_cache
from typing import Annotated

from fastapi import Depends, Query
from sqlalchemy.orm import Session, sessionmaker

from app.application.interfaces.assistant_service import IAssistantService
from app.application.interfaces.auth_service import IAuthService
from app.application.interfaces.chat_service import IChatService
from app.application.interfaces.document_service import IDocumentService
from app.application.interfaces.ingestion_service import IIngestionQueue, IIngestionService
from app.application.interfaces.usage_service import IUsageService
from app.application.rag.retrieval import Retriever
from app.application.services.assistant_service import AssistantService
from app.application.services.auth_service import AuthService
from app.application.services.chat_service import ChatService
from app.application.services.document_service import DocumentService
from app.application.services.ingestion_service import IngestionQueue, IngestionService
from app.application.services.usage_service import UsageService
from app.application.tools.builtin import BUILTIN_TOOLS
from app.application.tools.documents import search_documents_tool
from app.application.tools.registry import ToolRegistry
from app.core.Config import get_settings
from app.domain.dtos.common import Pagination
from app.domain.interfaces.embedding_provider import IEmbeddingProvider
from app.domain.interfaces.file_storage import IFileStorage
from app.domain.interfaces.llm_provider import ILLMProvider
from app.domain.interfaces.reranker import IReranker
from app.infrastructure.database.session import SessionLocal, get_db
from app.infrastructure.embeddings.providers import LocalEmbeddingProvider, OpenAICompatibleEmbeddingProvider
from app.infrastructure.embeddings.reranker import LocalReranker
from app.infrastructure.llm.openai_compatible import OpenAICompatibleProvider
from app.infrastructure.persistence.chat_repository import ChatRepository
from app.infrastructure.persistence.document_repository import DocumentRepository
from app.infrastructure.persistence.usage_repository import UsageRepository
from app.infrastructure.persistence.user_repository import UserRepository
from app.infrastructure.storage.local import LocalFileStorage
from app.infrastructure.vectorstore.chunk_repository import ChunkRepository

DbSession = Annotated[Session, Depends(get_db)]


def pagination_params(
    limit: Annotated[int, Query(ge=1, le=100, description="Maximum items to return.")] = 50,
    offset: Annotated[int, Query(ge=0, description="Number of items to skip.")] = 0,
) -> Pagination:
    return Pagination(limit=limit, offset=offset)


# --- files and models -------------------------------------------------------------


@lru_cache
def get_storage() -> IFileStorage:
    return LocalFileStorage(get_settings().storage_dir)


@lru_cache
def get_embedding_provider() -> IEmbeddingProvider:
    settings = get_settings()
    if settings.embedding_provider == "local":
        return LocalEmbeddingProvider(settings.embedding_model, settings.model_cache_dir)
    return OpenAICompatibleEmbeddingProvider(
        api_key=settings.embedding_api_key.get_secret_value() if settings.embedding_api_key else "",
        base_url=settings.embedding_base_url,
        model=settings.embedding_model,
    )


@lru_cache
def _build_reranker() -> IReranker | None:
    settings = get_settings()
    return LocalReranker(settings.reranker_model, settings.model_cache_dir) if settings.reranker_enabled else None


@lru_cache
def _build_provider() -> ILLMProvider:
    settings = get_settings()
    return OpenAICompatibleProvider(
        api_key=settings.llm_api_key.get_secret_value() if settings.llm_api_key else "",
        base_url=settings.llm_base_url,
        model=settings.llm_model,
        timeout_seconds=settings.llm_timeout_seconds,
        max_retries=settings.llm_max_retries,
        default_temperature=settings.llm_temperature,
        default_max_output_tokens=settings.llm_max_output_tokens,
    )


def get_llm_provider() -> ILLMProvider:
    """Raises LLMConfigurationError (503) if no key is set, so the rest of the
    API keeps working without LLM configuration."""
    return _build_provider()


def get_retriever(embedder: Annotated[IEmbeddingProvider, Depends(get_embedding_provider)]) -> Retriever:
    return Retriever(embedder, _build_reranker())


def get_tool_registry(retriever: Annotated[Retriever, Depends(get_retriever)]) -> ToolRegistry | None:
    """The tools the model may call, or None when tool calling is disabled."""
    if not get_settings().llm_tools_enabled:
        return None
    return ToolRegistry([*BUILTIN_TOOLS, search_documents_tool(retriever)])


def get_mcp_tools(retriever: Annotated[Retriever, Depends(get_retriever)]) -> ToolRegistry:
    """The tools other AI apps may call over MCP."""
    return ToolRegistry([*BUILTIN_TOOLS, search_documents_tool(retriever)])


def get_tool_repositories(db: DbSession) -> dict:
    """The data access a ToolContext needs."""
    return {"chats": ChatRepository(db), "documents": DocumentRepository(db), "chunks": ChunkRepository(db)}


# --- services ---------------------------------------------------------------------


def get_auth_service(db: DbSession) -> IAuthService:
    return AuthService(db, UserRepository(db))


def get_chat_service(db: DbSession) -> IChatService:
    return ChatService(db, ChatRepository(db))


def get_usage_service(db: DbSession) -> IUsageService:
    return UsageService(db, UsageRepository(db))


def get_document_service(db: DbSession, storage: Annotated[IFileStorage, Depends(get_storage)]) -> IDocumentService:
    return DocumentService(db, storage, DocumentRepository(db))


def get_assistant_service(
    db: DbSession,
    provider: Annotated[ILLMProvider, Depends(get_llm_provider)],
    tools: Annotated[ToolRegistry | None, Depends(get_tool_registry)],
    usage: Annotated[IUsageService, Depends(get_usage_service)],
) -> IAssistantService:
    return AssistantService(
        db,
        provider,
        tools,
        chats=ChatRepository(db),
        documents=DocumentRepository(db),
        chunks=ChunkRepository(db),
        usage=usage,
    )


# --- background indexing ----------------------------------------------------------


def build_ingestion_service(
    session_factory: sessionmaker[Session], storage: IFileStorage, embedder: IEmbeddingProvider
) -> IIngestionService:
    return IngestionService(session_factory, storage, embedder, DocumentRepository, ChunkRepository)


@lru_cache
def get_ingestion_queue() -> IIngestionQueue:
    return IngestionQueue(build_ingestion_service(SessionLocal, get_storage(), get_embedding_provider()))


def shutdown_ingestion_queue() -> None:
    if get_ingestion_queue.cache_info().currsize:
        get_ingestion_queue().shutdown()
        get_ingestion_queue.cache_clear()
