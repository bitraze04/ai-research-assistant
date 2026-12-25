import uuid
from abc import ABC, abstractmethod


class IIngestionService(ABC):
    """Turns an uploaded file into searchable passages."""

    @abstractmethod
    def process(self, document_id: uuid.UUID) -> None: ...


class IIngestionQueue(ABC):
    """Runs ingestion in the background."""

    @abstractmethod
    def submit(self, document_id: uuid.UUID) -> None: ...

    @abstractmethod
    def shutdown(self) -> None: ...
