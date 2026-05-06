from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from app.domain.enums.audit import (
    AuditTargetTypeEnum,
    AuditActionEnum,
    AuditSeverityEnum,
)
from app.domain.shared.events import DomainAuditEvent
from app.domain.shared.mixins.timestamps import utcnow

if TYPE_CHECKING:
    from app.domain.dashboard_cache.entities import DashboardCache


@dataclass(frozen=True)
class DashboardCacheEvent(DomainAuditEvent):
    occurred_at: datetime = field(default_factory=utcnow)


@dataclass(frozen=True)
class DashboardCacheCreated(DashboardCacheEvent):
    """Raised when a new dashboard cache entry is created."""
    pass

@dataclass(frozen=True)
class DashboardCacheUpdated(DashboardCacheEvent):
    pass

@dataclass(frozen=True)
class DashboardCacheDeleted(DashboardCacheEvent):
    pass

@dataclass(frozen=True)
class DashboardCacheInvalidated(DashboardCacheEvent):
    pass


def event_cache_created(cache: DashboardCache, actor_id: Optional[int] = None) -> DashboardCacheCreated:
    return DashboardCacheCreated(
        actor_admin_id=actor_id,
        target_id=str(cache.id),
        target_type=AuditTargetTypeEnum.SYSTEM.value, # SYSTEM or DASHBOARD?
        action=AuditActionEnum.CREATE.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={
            "dashboard_id": cache.dashboard_id,
            "key": cache.key,
        },
    )

def event_cache_updated(cache: DashboardCache, actor_id: Optional[int] = None) -> DashboardCacheUpdated:
    return DashboardCacheUpdated(
        actor_admin_id=actor_id,
        target_id=str(cache.id),
        target_type=AuditTargetTypeEnum.SYSTEM.value,
        action=AuditActionEnum.UPDATE.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={
            "dashboard_id": cache.dashboard_id,
            "key": cache.key,
        },
    )

def event_cache_deleted(cache: DashboardCache, actor_id: Optional[int] = None) -> DashboardCacheDeleted:
    return DashboardCacheDeleted(
        actor_admin_id=actor_id,
        target_id=str(cache.id),
        target_type=AuditTargetTypeEnum.SYSTEM.value,
        action=AuditActionEnum.DELETE.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={
            "deleted_at": str(utcnow()),
        },
    )

def event_cache_invalidated(pattern: str, count: int, actor_id: Optional[int] = None) -> DashboardCacheInvalidated:
    return DashboardCacheInvalidated(
        actor_admin_id=actor_id,
        target_id="multiple",
        target_type=AuditTargetTypeEnum.SYSTEM.value,
        action=AuditActionEnum.DELETE.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={
            "operation": "invalidate_by_pattern",
            "pattern": pattern,
            "invalidated_count": count,
        },
    )
