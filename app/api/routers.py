from fastapi import APIRouter

from app.api.v1 import auth, chat, documents, mcp, usage

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(chat.router)
api_router.include_router(documents.router)
api_router.include_router(usage.router)
api_router.include_router(mcp.router)
