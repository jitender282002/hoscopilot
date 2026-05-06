from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING

from app.domain.enums.audit import (
    AuditTargetTypeEnum,
    AuditActionEnum,
    AuditSeverityEnum,
)
from app.domain.shared.events import DomainAuditEvent
from app.domain.shared.mixins.timestamps import utcnow

if TYPE_CHECKING:
    from app.domain.ai_agent_logs.entities import AIAgentLog


@dataclass(frozen=True)
class AIAgentLogEvent(DomainAuditEvent):
    occurred_at: datetime = field(default_factory=utcnow)


@dataclass(frozen=True)
class AIAgentLogCreated(AIAgentLogEvent):
    """Raised when a new AI Agent Log is created."""
    pass


def event_log_created(log: AIAgentLog) -> AIAgentLogCreated:
    return AIAgentLogCreated(
        actor_admin_id=None, # System action or inferred from context?
                             # The log has user_id optionally.
                             # If we can't trust actor, we use None or system ID?
        target_id=str(log.id),
        target_type=AuditTargetTypeEnum.SYSTEM.value, # AGENT_LOG not in enum? SYSTEM is safe.
        action=AuditActionEnum.CREATE.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={
            "agent_id": log.agent_id,
            "session_id": log.session_id,
            "log_level": log.log_level.value,
        },
    )
