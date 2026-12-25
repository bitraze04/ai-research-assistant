from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.Dependencies import get_auth_service
from app.application.interfaces.auth_service import IAuthService
from app.domain.dtos.auth import Token, UserCreate, UserRead
from app.middleware.AuthMiddleware import CurrentUser

router = APIRouter(prefix="/auth", tags=["auth"])

Service = Annotated[IAuthService, Depends(get_auth_service)]


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, service: Service) -> UserRead:
    """Create an account. Returns 409 if the email is already registered."""
    return service.register(data)


@router.post("/login", response_model=Token)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], service: Service) -> Token:
    """OAuth2 password flow (form-encoded). Put the account email in the `username` field."""
    return service.login(form.username, form.password)


@router.get("/me", response_model=UserRead)
def me(user: CurrentUser) -> UserRead:
    return user
