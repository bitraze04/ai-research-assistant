from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.dependencies.auth import CurrentUser, DbSession
from app.schemas.auth import Token, UserCreate, UserRead
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, db: DbSession) -> UserRead:
    """Create an account. Returns 409 if the email is already registered."""
    return AuthService(db).register(data)


@router.post("/login", response_model=Token)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession) -> Token:
    """OAuth2 password flow (form-encoded). Put the account email in the `username` field."""
    return AuthService(db).login(form.username, form.password)


@router.get("/me", response_model=UserRead)
def me(user: CurrentUser) -> UserRead:
    return user
