from __future__ import annotations

from typing import Optional

from app.domain.ai_agent_logs.entities import AIAgentLog
from app.infrastructure.db.models.ai_agent_log import AIAgentLogModel


class AIAgentLogMapper:
    """Mapper between AI agent log domain entity and database model."""

    @staticmethod
    def to_model(entity: AIAgentLog) -> AIAgentLogModel:
        """Convert domain entity to database model."""
        return AIAgentLogModel(
            id=entity.id,
            organization_id=entity.organization_id,
            org_user_id=entity.org_user_id,
            query_text=entity.query_text,
            plan_json=entity.plan_json,
            tools_used=entity.tools_used,
            actions_suggested=entity.actions_suggested,
            result_summary=entity.result_summary,
            confidence=entity.confidence,
            is_error=entity.is_error,
            created_at=entity.created_at,
        )

    @staticmethod
    def to_domain(model: Optional[AIAgentLogModel]) -> Optional[AIAgentLog]:
        """Convert database model to domain entity."""
        if model is None:
            return None

        return AIAgentLog(
            id=model.id,
            organization_id=model.organization_id,
            org_user_id=model.org_user_id,
            query_text=model.query_text,
            plan_json=model.plan_json,
            tools_used=model.tools_used,
            actions_suggested=model.actions_suggested,
            result_summary=model.result_summary,
            confidence=model.confidence,
            is_error=model.is_error,
            created_at=model.created_at,
        )
