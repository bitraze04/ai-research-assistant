from decimal import Decimal

from pydantic import BaseModel


class ModelUsage(BaseModel):
    model: str
    requests: int
    failed_requests: int
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: Decimal
    avg_latency_ms: int


class ToolUsage(BaseModel):
    tool: str
    calls: int
    failed_calls: int
    avg_latency_ms: int


class UsageSummary(BaseModel):
    """Totals for the current user. Failed calls count as requests with zero tokens."""

    requests: int
    failed_requests: int
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: Decimal
    by_model: list[ModelUsage]
    tools: list[ToolUsage]
