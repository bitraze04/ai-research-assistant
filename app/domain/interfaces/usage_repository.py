import uuid
from abc import ABC, abstractmethod

from app.domain.entities.tool_invocation import ToolInvocation
from app.domain.entities.usage import LLMUsage


class IUsageRepository(ABC):
    """Language model usage and the tool-call audit log."""

    @abstractmethod
    def add(self, usage: LLMUsage) -> LLMUsage: ...

    @abstractmethod
    def add_tool_invocation(self, invocation: ToolInvocation) -> None: ...

    @abstractmethod
    def tool_summary(self, user_id: uuid.UUID) -> list[dict]: ...

    @abstractmethod
    def summary_by_model(self, user_id: uuid.UUID) -> list[dict]: ...
