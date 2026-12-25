from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.api.Dependencies import DbSession, get_auth_service, get_mcp_tools, get_tool_repositories, get_usage_service
from app.api.McpServer import McpCall, McpResponse
from app.application.interfaces.auth_service import IAuthService
from app.application.interfaces.usage_service import IUsageService
from app.application.tools.base import ToolContext
from app.application.tools.registry import ToolRegistry
from app.domain.dtos.auth import McpKeyCreated, McpKeyStatus
from app.middleware.AuthMiddleware import CurrentUser, McpUser

router = APIRouter(prefix="/mcp", tags=["mcp"])

Auth = Annotated[IAuthService, Depends(get_auth_service)]


# Not in the API docs: MCP apps speak their own protocol here, not REST.
@router.post("", include_in_schema=False)
def mcp_endpoint(
    request: Request,
    user: McpUser,
    db: DbSession,
    tools: Annotated[ToolRegistry, Depends(get_mcp_tools)],
    repositories: Annotated[dict, Depends(get_tool_repositories)],
    usage: Annotated[IUsageService, Depends(get_usage_service)],
) -> Response:
    return McpResponse(request.app.state.mcp, McpCall(db, tools, ToolContext(user=user, **repositories), usage))


@router.get("/key", response_model=McpKeyStatus)
def get_key(user: CurrentUser):
    """Whether you have a key for connecting AI apps, and since when."""
    return McpKeyStatus(created_at=user.mcp_key_created_at)


@router.post("/key", response_model=McpKeyCreated, status_code=status.HTTP_201_CREATED)
def create_key(user: CurrentUser, auth: Auth):
    """Create a key for connecting AI apps. It is shown only once, and replaces
    your previous key, which stops working."""
    return auth.create_mcp_key(user)


@router.delete("/key", status_code=status.HTTP_204_NO_CONTENT)
def delete_key(user: CurrentUser, auth: Auth) -> Response:
    """Disconnect all AI apps by deleting your key."""
    auth.delete_mcp_key(user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
