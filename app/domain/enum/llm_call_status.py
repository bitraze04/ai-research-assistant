import enum


class LLMCallStatus(str, enum.Enum):
    SUCCESS = "success"
    ERROR = "error"
