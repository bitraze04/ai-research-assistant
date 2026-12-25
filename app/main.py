import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.Dependencies import DbSession, shutdown_ingestion_queue
from app.api.ExceptionHandlers import register_exception_handlers
from app.api.McpServer import create_mcp_manager
from app.api.routers import api_router
from app.application.services.ingestion_service import fail_interrupted_documents
from app.core.Config import get_settings
from app.infrastructure.database.session import SessionLocal
from app.infrastructure.persistence.document_repository import DocumentRepository
from app.middleware.BodyLimitMiddleware import BodySizeLimitMiddleware

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    try:
        with SessionLocal() as db:
            if count := fail_interrupted_documents(db, DocumentRepository(db)):
                logger.warning("Marked %d interrupted document(s) as failed", count)
    except SQLAlchemyError:
        # The API still starts without a database, as before.
        logger.warning("Could not check for interrupted documents. Is the database running and migrated?")
    app.state.mcp = create_mcp_manager(app.title, app.version)
    async with app.state.mcp.run():
        yield
    shutdown_ingestion_queue()


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(level=logging.DEBUG if settings.debug else logging.INFO)
    # At DEBUG level these log whole requests: users' messages and document text.
    for name in ("openai", "httpcore", "httpcore2"):
        logging.getLogger(name).setLevel(logging.INFO)

    app = FastAPI(title=settings.app_name, version="0.1.0", debug=settings.debug, lifespan=lifespan)
    app.add_middleware(BodySizeLimitMiddleware, max_file_bytes=settings.max_document_size_bytes)
    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.api_v1_prefix)

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        """The process is running. Doesn't check the database: restarting the
        API can't fix a database outage."""
        return {"status": "ok"}

    # For the deployment platform, not API clients, so it isn't in the schema.
    @app.get("/ready", include_in_schema=False)
    def ready(db: DbSession) -> dict[str, str]:
        """The API can serve requests: it can reach its database."""
        try:
            db.execute(text("SELECT 1"))
        except SQLAlchemyError:
            logger.warning("Readiness check failed: the database is unreachable")
            raise HTTPException(status_code=503, detail="The database is unavailable.") from None
        return {"status": "ready"}

    return app


app = create_app()
