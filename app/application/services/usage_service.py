import logging
import uuid
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.orm import Session

from app.application.interfaces.usage_service import IUsageService
from app.application.tools.base import ToolOutcome
from app.core.Config import get_settings
from app.domain.dtos.usage import ModelUsage, ToolUsage, UsageSummary
from app.domain.entities.tool_invocation import ToolInvocation
from app.domain.entities.usage import LLMUsage
from app.domain.entities.user import User
from app.domain.enum.llm_call_status import LLMCallStatus
from app.domain.exceptions.llm import LLMError
from app.domain.interfaces.llm_provider import ILLMProvider, LLMResult
from app.domain.interfaces.usage_repository import IUsageRepository

logger = logging.getLogger(__name__)


def estimate_cost_micro_usd(input_tokens: int, output_tokens: int) -> int:
    settings = get_settings()
    # tokens * (USD per million tokens) = micro-USD exactly.
    cost = input_tokens * settings.llm_input_cost_per_mtok + output_tokens * settings.llm_output_cost_per_mtok
    return int(cost.to_integral_value(rounding=ROUND_HALF_UP))


class UsageService(IUsageService):
    def __init__(self, db: Session, repo: IUsageRepository):
        self.db = db
        self.repo = repo

    def record_success(
        self,
        *,
        user_id: uuid.UUID,
        session_id: uuid.UUID | None,
        purpose: str,
        provider: ILLMProvider,
        result: LLMResult,
    ) -> None:
        self.repo.add(
            LLMUsage(
                user_id=user_id,
                session_id=session_id,
                purpose=purpose,
                provider=provider.name,
                model=result.model,
                status=LLMCallStatus.SUCCESS,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                latency_ms=result.latency_ms,
                cost_micro_usd=estimate_cost_micro_usd(result.input_tokens, result.output_tokens),
            )
        )

    def record_failure(
        self,
        *,
        user_id: uuid.UUID,
        session_id: uuid.UUID | None,
        purpose: str,
        provider: ILLMProvider,
        error: LLMError,
        result: LLMResult | None = None,
    ) -> None:
        """Record a failed call in its own transaction; never raises.

        Pass `result` when the model answered but the answer was unusable, so
        the tokens it consumed are still counted.
        """
        try:
            self.repo.add(
                LLMUsage(
                    user_id=user_id,
                    session_id=session_id,
                    purpose=purpose,
                    provider=provider.name,
                    model=result.model if result else provider.model,
                    status=LLMCallStatus.ERROR,
                    error_code=error.code,
                    input_tokens=result.input_tokens if result else 0,
                    output_tokens=result.output_tokens if result else 0,
                    latency_ms=result.latency_ms if result else 0,
                    cost_micro_usd=estimate_cost_micro_usd(result.input_tokens, result.output_tokens) if result else 0,
                )
            )
            self.db.commit()
        except Exception:  # accounting must not mask the original error
            self.db.rollback()
            logger.exception("Failed to record LLM usage failure")

    def summary(self, user: User) -> UsageSummary:
        rows = self.repo.summary_by_model(user.id)
        models = [
            ModelUsage(
                model=r["model"],
                requests=r["requests"],
                failed_requests=r["failed_requests"] or 0,
                input_tokens=r["input_tokens"] or 0,
                output_tokens=r["output_tokens"] or 0,
                estimated_cost_usd=Decimal(r["cost_micro_usd"] or 0) / 1_000_000,
                avg_latency_ms=round(float(r["avg_latency_ms"] or 0)),
            )
            for r in rows
        ]
        tools = [
            ToolUsage(
                tool=r["tool"],
                calls=r["calls"],
                failed_calls=r["failed_calls"] or 0,
                avg_latency_ms=round(float(r["avg_latency_ms"] or 0)),
            )
            for r in self.repo.tool_summary(user.id)
        ]
        return UsageSummary(
            requests=sum(m.requests for m in models),
            failed_requests=sum(m.failed_requests for m in models),
            input_tokens=sum(m.input_tokens for m in models),
            output_tokens=sum(m.output_tokens for m in models),
            estimated_cost_usd=sum((m.estimated_cost_usd for m in models), Decimal(0)),
            by_model=models,
            tools=tools,
        )

    def record_tool_outcomes(
        self,
        *,
        user_id: uuid.UUID,
        session_id: uuid.UUID | None,
        message_id: int | None,
        outcomes: list[ToolOutcome],
    ) -> None:
        for position, outcome in enumerate(outcomes):
            self.repo.add_tool_invocation(
                ToolInvocation(
                    user_id=user_id,
                    session_id=session_id,
                    message_id=message_id,
                    tool_name=outcome.name[:64],
                    status=LLMCallStatus.SUCCESS if outcome.ok else LLMCallStatus.ERROR,
                    error_code=outcome.error_code,
                    latency_ms=outcome.latency_ms,
                    position=position,
                )
            )
