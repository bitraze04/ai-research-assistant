from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.Dependencies import get_usage_service
from app.application.interfaces.usage_service import IUsageService
from app.domain.dtos.usage import UsageSummary
from app.middleware.AuthMiddleware import CurrentUser

router = APIRouter(prefix="/usage", tags=["usage"])

Service = Annotated[IUsageService, Depends(get_usage_service)]


@router.get("", response_model=UsageSummary)
def usage_summary(user: CurrentUser, service: Service):
    """Language model usage for the current user: requests, tokens, estimated cost."""
    return service.summary(user)
