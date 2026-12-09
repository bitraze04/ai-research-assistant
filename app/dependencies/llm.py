from functools import lru_cache

from app.ai.llm.base import LLMProvider
from app.ai.llm.openai_compatible import OpenAICompatibleProvider
from app.ai.tools.builtin import BUILTIN_TOOLS
from app.ai.tools.registry import ToolRegistry
from app.core.config import get_settings


@lru_cache
def _build_provider() -> LLMProvider:
    settings = get_settings()
    return OpenAICompatibleProvider(
        api_key=settings.llm_api_key.get_secret_value() if settings.llm_api_key else "",
        base_url=settings.llm_base_url,
        model=settings.llm_model,
        timeout_seconds=settings.llm_timeout_seconds,
        max_retries=settings.llm_max_retries,
        default_temperature=settings.llm_temperature,
        default_max_output_tokens=settings.llm_max_output_tokens,
    )


def get_llm_provider() -> LLMProvider:
    """FastAPI dependency. Raises LLMConfigurationError (503) if no key is set,
    so the rest of the API keeps working without LLM configuration."""
    return _build_provider()


@lru_cache
def get_tool_registry() -> ToolRegistry | None:
    """The tools the model may call, or None when tool calling is disabled."""
    if not get_settings().llm_tools_enabled:
        return None
    return ToolRegistry(BUILTIN_TOOLS)
