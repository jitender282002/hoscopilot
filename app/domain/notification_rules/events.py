from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any, TYPE_CHECKING

from app.domain.enums.audit import (
    AuditTargetTypeEnum,
    AuditActionEnum,
    AuditSeverityEnum,
)
from app.domain.shared.events import DomainAuditEvent
from app.domain.shared.mixins.timestamps import utcnow

if TYPE_CHECKING:
    from app.domain.notification_rules.entities import NotificationRule


@dataclass(frozen=True)
class NotificationRuleEvent(DomainAuditEvent):
    old_data: Dict[str, Any] | None = None
    new_data: Dict[str, Any] | None = None
    occurred_at: datetime = field(default_factory=utcnow)


@dataclass(frozen=True)
class NotificationRuleCreated(NotificationRuleEvent):
    pass


@dataclass(frozen=True)
class NotificationRuleUpdated(NotificationRuleEvent):
    pass


@dataclass(frozen=True)
class NotificationRuleDeleted(NotificationRuleEvent):
    pass


def event_notification_rule_created(rule: NotificationRule, actor_id: int | None = None) -> NotificationRuleCreated:
    return NotificationRuleCreated(
        actor_admin_id=actor_id,
        target_id=str(rule.id),
        target_type=AuditTargetTypeEnum.NOTIFICATION_RULE.value,
        action=AuditActionEnum.CREATE.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={
            "name": rule.name,
            "event_type": rule.event_type,
            "channels": rule.channels,
        },
    )


def event_notification_rule_updated(
    rule: NotificationRule,
    actor_id: int | None,
    old_data: Dict[str, Any],
    new_data: Dict[str, Any]
) -> NotificationRuleUpdated:
    return NotificationRuleUpdated(
        actor_admin_id=actor_id,
        target_id=str(rule.id),
        target_type=AuditTargetTypeEnum.NOTIFICATION_RULE.value,
        action=AuditActionEnum.UPDATE.value,
        severity=AuditSeverityEnum.INFO.value,
        old_data=old_data,
        new_data=new_data,
    )


def event_notification_rule_deleted(rule: NotificationRule, actor_id: int | None = None) -> NotificationRuleDeleted:
    return NotificationRuleDeleted(
        actor_admin_id=actor_id,
        target_id=str(rule.id),
        target_type=AuditTargetTypeEnum.NOTIFICATION_RULE.value,
        action=AuditActionEnum.DELETE.value,
        severity=AuditSeverityEnum.WARNING.value,
        new_data={"deleted_at": str(utcnow())},
    )
