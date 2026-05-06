from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any

from app.domain.enums.audit import (
    AuditActionEnum,
    AuditSeverityEnum,
)
from app.domain.shared.events import DomainAuditEvent
from app.domain.shared.mixins.timestamps import utcnow


@dataclass(frozen=True)
class EscalationRuleEvent(DomainAuditEvent):
    """Base event for escalation rules."""
    occurred_at: datetime = field(default_factory=utcnow)
    old_data: Dict[str, Any] | None = None
    new_data: Dict[str, Any] | None = None


@dataclass(frozen=True)
class EscalationRuleCreated(EscalationRuleEvent):
    """Raised when an Escalation Rule is created."""
    pass


@dataclass(frozen=True)
class EscalationRuleUpdated(EscalationRuleEvent):
    """Raised when an Escalation Rule is updated."""
    pass


@dataclass(frozen=True)
class EscalationRuleDeleted(EscalationRuleEvent):
    """Raised when an Escalation Rule is deleted."""
    pass


def event_rule_created(
    rule_id: str,
    actor_id: str,
    data: Dict[str, Any]
) -> EscalationRuleCreated:
    return EscalationRuleCreated(
        target_id=rule_id,
        target_type="escalation_rule", # Using string if enum missing, or add to enum
        action=AuditActionEnum.CREATE.value,
        severity=AuditSeverityEnum.INFO.value,
        actor_org_user_id=actor_id if not actor_id.isdigit() else None,
        actor_admin_id=int(actor_id) if actor_id.isdigit() else None,
        new_data=data
    )


def event_rule_updated(
    rule_id: str,
    actor_id: str,
    old_data: Dict[str, Any],
    new_data: Dict[str, Any]
) -> EscalationRuleUpdated:
    return EscalationRuleUpdated(
        target_id=rule_id,
        target_type="escalation_rule",
        action=AuditActionEnum.UPDATE.value,
        severity=AuditSeverityEnum.INFO.value,
        actor_org_user_id=actor_id if not actor_id.isdigit() else None,
        actor_admin_id=int(actor_id) if actor_id.isdigit() else None,
        old_data=old_data,
        new_data=new_data
    )


def event_rule_deleted(
    rule_id: str,
    actor_id: str,
    deleted_data: Dict[str, Any]
) -> EscalationRuleDeleted:
    return EscalationRuleDeleted(
        target_id=rule_id,
        target_type="escalation_rule",
        action=AuditActionEnum.DELETE.value,
        severity=AuditSeverityEnum.WARNING.value,
        actor_org_user_id=actor_id if not actor_id.isdigit() else None,
        actor_admin_id=int(actor_id) if actor_id.isdigit() else None,
        old_data=deleted_data,
        new_data=None
    )
