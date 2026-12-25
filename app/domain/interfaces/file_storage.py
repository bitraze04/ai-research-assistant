import uuid
from abc import ABC, abstractmethod
from pathlib import Path
from typing import BinaryIO


class IFileStorage(ABC):
    """Where uploaded files are kept."""

    @abstractmethod
    def new_key(self, user_id: uuid.UUID) -> str: ...

    @abstractmethod
    def path(self, key: str) -> Path: ...

    @abstractmethod
    def save(self, key: str, source: BinaryIO) -> None: ...

    @abstractmethod
    def delete(self, key: str) -> None: ...
