"""JWT bearer token validation.

A FastAPI dependency rather than an ASGI middleware: each endpoint opts in by
asking for `CurrentUser`, and the API docs show which ones need a login.
"""

from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer

from app.api.Dependencies import get_auth_service
from app.application.interfaces.auth_service import IAuthService
from app.core.Config import get_settings
from app.domain.entities.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{get_settings().api_v1_prefix}/auth/login")


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)], auth: Annotated[IAuthService, Depends(get_auth_service)]
) -> User:
    return auth.get_user_from_token(token)


CurrentUser = Annotated[User, Depends(get_current_user)]
