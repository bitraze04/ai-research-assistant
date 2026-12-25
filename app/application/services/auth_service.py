import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.application.interfaces.auth_service import IAuthService
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_dummy_password,
    verify_password,
)
from app.domain.dtos.auth import Token, UserCreate
from app.domain.entities.user import User
from app.domain.exceptions.application_exception import AuthenticationError, ConflictError
from app.domain.interfaces.user_repository import IUserRepository


class AuthService(IAuthService):
    def __init__(self, db: Session, users: IUserRepository):
        self.db = db
        self.users = users

    def register(self, data: UserCreate) -> User:
        if self.users.get_by_email(data.email) is not None:
            raise ConflictError("An account with this email already exists.")
        user = User(email=data.email, hashed_password=hash_password(data.password))
        try:
            self.users.add(user)
            self.db.commit()
        except IntegrityError:  # concurrent registration with the same email
            self.db.rollback()
            raise ConflictError("An account with this email already exists.") from None
        return user

    def login(self, email: str, password: str) -> Token:
        user = self.users.get_by_email(email.strip().lower())
        if user is None:
            verify_dummy_password(password)
            raise AuthenticationError("Incorrect email or password.")
        if not verify_password(password, user.hashed_password):
            raise AuthenticationError("Incorrect email or password.")
        if not user.is_active:
            raise AuthenticationError("This account is inactive.")
        token, expires_in = create_access_token(user.id)
        return Token(access_token=token, expires_in=expires_in)

    def get_user_from_token(self, token: str) -> User:
        user_id: uuid.UUID | None = decode_access_token(token)
        if user_id is None:
            raise AuthenticationError()
        user = self.users.get_by_id(user_id)
        if user is None or not user.is_active:
            raise AuthenticationError()
        return user
