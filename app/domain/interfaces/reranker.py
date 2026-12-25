from abc import ABC, abstractmethod


class IReranker(ABC):
    @abstractmethod
    def scores(self, query: str, texts: list[str]) -> list[float]: ...
