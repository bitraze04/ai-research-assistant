import uuid
from abc import ABC, abstractmethod

from app.application.tools.base import ToolOutcome
from app.domain.dtos.usage import UsageSummary
from app.domain.entities.user import User
from app.domain.exceptions.llm import LLMError
from app.domain.interfaces.llm_provider import ILLMProvider, LLMResult


class IUsageService(ABC):
    """Records and summarises language model usage."""

    @abstractmethod
    def record_success(
        self,
        *,
        user_id: uuid.UUID,
        session_id: uuid.UUID | None,
        purpose: str,
        provider: ILLMProvider,
        result: LLMResult,
    ) -> None: ...

    @abstractmethod
    def record_failure(
        self,
        *,
        user_id: uuid.UUID,
        session_id: uuid.UUID | None,
        purpose: str,
        provider: ILLMProvider,
        error: LLMError,
        result: LLMResult | None = None,
    ) -> None: ...

    @abstractmethod
    def summary(self, user: User) -> UsageSummary: ...

    @abstractmethod
    def record_tool_outcomes(
        self,
        *,
        user_id: uuid.UUID,
        session_id: uuid.UUID | None,
        message_id: int | None,
        outcomes: list[ToolOutcome],
    ) -> None: ...
