from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any

from app.domain.enums.audit import (
    AuditTargetTypeEnum,
    AuditActionEnum,
    AuditSeverityEnum,
)
from app.domain.shared.events import DomainAuditEvent
from app.domain.shared.mixins.timestamps import utcnow


@dataclass(frozen=True)
class SystemSettingEvent(DomainAuditEvent):
    """Base event for system settings."""
    occurred_at: datetime = field(default_factory=utcnow)
    old_data: Dict[str, Any] | None = None
    new_data: Dict[str, Any] | None = None


@dataclass(frozen=True)
class SystemSettingUpdated(SystemSettingEvent):
    """Raised when a system setting is updated."""
    setting_key: str | None = None


def event_setting_updated(
    key: str,
    actor_id: str,
    old_value: Any,
    new_value: Any
) -> SystemSettingUpdated:
    return SystemSettingUpdated(
        target_id=key,
        target_type=AuditTargetTypeEnum.SYSTEM.value,
        action=AuditActionEnum.UPDATE.value,
        severity=AuditSeverityEnum.WARNING.value, # System settings changes are sensitive
        actor_org_user_id=actor_id if not actor_id.isdigit() else None,
        actor_admin_id=int(actor_id) if actor_id.isdigit() else None,
        old_data={"value": old_value},
        new_data={"value": new_value},

        setting_key=key
    )

@dataclass(frozen=True)
class SystemSettingsBulkUpdated(SystemSettingEvent):
    """Raised when multiple system settings are updated at once."""
    pass

def event_settings_bulk_updated(
    actor_id: str,
    count: int,
    keys: list[str]
) -> SystemSettingsBulkUpdated:
    return SystemSettingsBulkUpdated(
        target_id="multiple",
        target_type=AuditTargetTypeEnum.SYSTEM.value,
        action=AuditActionEnum.UPDATE.value,
        severity=AuditSeverityEnum.WARNING.value,
        actor_org_user_id=actor_id if not actor_id.isdigit() else None,
        actor_admin_id=int(actor_id) if actor_id.isdigit() else None,
        new_data={
            "count": count,
            "updated_keys": keys
        }
    )
