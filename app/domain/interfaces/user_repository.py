import uuid
from abc import ABC, abstractmethod

from app.domain.entities.user import User


class IUserRepository(ABC):
    """User accounts."""

    @abstractmethod
    def get_by_id(self, user_id: uuid.UUID) -> User | None: ...

    @abstractmethod
    def get_by_email(self, email: str) -> User | None: ...

    @abstractmethod
    def get_by_mcp_key_hash(self, key_hash: str) -> User | None: ...

    @abstractmethod
    def add(self, user: User) -> User: ...
