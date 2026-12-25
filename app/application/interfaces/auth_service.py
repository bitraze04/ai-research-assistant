from abc import ABC, abstractmethod

from app.domain.dtos.auth import McpKeyCreated, Token, UserCreate
from app.domain.entities.user import User


class IAuthService(ABC):
    """Accounts and login."""

    @abstractmethod
    def register(self, data: UserCreate) -> User: ...

    @abstractmethod
    def login(self, email: str, password: str) -> Token: ...

    @abstractmethod
    def get_user_from_token(self, token: str) -> User: ...

    @abstractmethod
    def create_mcp_key(self, user: User) -> McpKeyCreated: ...

    @abstractmethod
    def delete_mcp_key(self, user: User) -> None: ...

    @abstractmethod
    def get_user_from_mcp_key(self, key: str) -> User: ...
