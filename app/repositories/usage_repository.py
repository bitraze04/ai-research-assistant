import uuid

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models.usage import LLMCallStatus, LLMUsage


class UsageRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, usage: LLMUsage) -> LLMUsage:
        self.db.add(usage)
        self.db.flush()
        return usage

    def summary_by_model(self, user_id: uuid.UUID) -> list[dict]:
        stmt = (
            select(
                LLMUsage.model,
                func.count().label("requests"),
                func.sum(case((LLMUsage.status == LLMCallStatus.ERROR, 1), else_=0)).label("failed_requests"),
                func.sum(LLMUsage.input_tokens).label("input_tokens"),
                func.sum(LLMUsage.output_tokens).label("output_tokens"),
                func.sum(LLMUsage.cost_micro_usd).label("cost_micro_usd"),
                func.avg(LLMUsage.latency_ms).label("avg_latency_ms"),
            )
            .where(LLMUsage.user_id == user_id)
            .group_by(LLMUsage.model)
            .order_by(LLMUsage.model)
        )
        return [dict(row._mapping) for row in self.db.execute(stmt)]
