from fastapi import APIRouter

from app.dependencies.auth import CurrentUser, DbSession
from app.schemas.usage import UsageSummary
from app.services.usage_service import UsageService

router = APIRouter(prefix="/usage", tags=["usage"])


@router.get("", response_model=UsageSummary)
def usage_summary(user: CurrentUser, db: DbSession):
    """Language model usage for the current user: requests, tokens, estimated cost."""
    return UsageService(db).summary(user)
