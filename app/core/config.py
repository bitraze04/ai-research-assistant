from decimal import Decimal
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables / `.env`."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "AI Research & Knowledge Assistant"
    app_env: Literal["development", "test", "production"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    database_url: str = "postgresql+psycopg://postgres:password@localhost:5432/ai_research_assistant"

    # Required: no default, so the app refuses to start with a missing secret.
    secret_key: str = Field(min_length=32)
    algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=30, gt=0)

    max_document_size_bytes: int = Field(default=25 * 1024 * 1024, gt=0)

    # LLM provider: any OpenAI-compatible API (Groq, Gemini, OpenRouter, OpenAI, ...).
    llm_api_key: SecretStr | None = None
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_model: str = "openai/gpt-oss-120b"
    llm_timeout_seconds: float = Field(default=60.0, gt=0)
    llm_max_retries: int = Field(default=2, ge=0, le=5)
    llm_temperature: float = Field(default=0.3, ge=0, le=2)
    llm_max_output_tokens: int = Field(default=2048, gt=0)
    # Approximate token budget for the conversation history sent to the model.
    llm_context_token_budget: int = Field(default=6000, gt=0)
    # Tool calling: the model may call approved backend tools while answering.
    llm_tools_enabled: bool = True
    llm_max_tool_rounds: int = Field(default=4, ge=1, le=10)
    llm_max_tool_calls_per_round: int = Field(default=5, ge=1, le=20)
    # Prices in USD per million tokens, for cost estimates (0 on free tiers).
    llm_input_cost_per_mtok: Decimal = Field(default=Decimal("0"), ge=0)
    llm_output_cost_per_mtok: Decimal = Field(default=Decimal("0"), ge=0)


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
