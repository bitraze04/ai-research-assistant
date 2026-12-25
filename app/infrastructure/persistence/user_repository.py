import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.entities.user import User
from app.domain.interfaces.user_repository import IUserRepository


class UserRepository(IUserRepository):
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email))

    def get_by_mcp_key_hash(self, key_hash: str) -> User | None:
        return self.db.scalar(select(User).where(User.mcp_key_hash == key_hash))

    def add(self, user: User) -> User:
        self.db.add(user)
        self.db.flush()
        return user
