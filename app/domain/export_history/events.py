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
    from app.domain.export_history.entities import ExportHistory


@dataclass(frozen=True)
class ExportHistoryEvent(DomainAuditEvent):
    occurred_at: datetime = field(default_factory=utcnow)


@dataclass(frozen=True)
class ExportHistoryCreated(ExportHistoryEvent):
    pass

@dataclass(frozen=True)
class ExportHistoryUpdated(ExportHistoryEvent):
    pass

@dataclass(frozen=True)
class ExportHistoryDeleted(ExportHistoryEvent):
    pass


def event_export_created(export: ExportHistory, actor_id: Optional[int] = None) -> ExportHistoryCreated:
    return ExportHistoryCreated(
        actor_admin_id=actor_id,
        target_id=str(export.id),
        target_type=AuditTargetTypeEnum.SYSTEM.value, # EXPORT?
        action=AuditActionEnum.CREATE.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={
            "format": export.format,
            "status": export.status,
            "entity": export.entity,
        },
    )

def event_export_updated(export: ExportHistory, actor_id: Optional[int] = None) -> ExportHistoryUpdated:
    return ExportHistoryUpdated(
        actor_admin_id=actor_id,
        target_id=str(export.id),
        target_type=AuditTargetTypeEnum.SYSTEM.value,
        action=AuditActionEnum.UPDATE.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={
            "status": export.status,
        },
    )

def event_export_deleted(export_id: str, actor_id: Optional[int] = None) -> ExportHistoryDeleted:
    return ExportHistoryDeleted(
        actor_admin_id=actor_id,
        target_id=str(export_id),
        target_type=AuditTargetTypeEnum.SYSTEM.value,
        action=AuditActionEnum.DELETE.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={
            "deleted_at": str(utcnow()),
        },
    )


@dataclass(frozen=True)
class ExportTaskCreated(ExportHistoryEvent):
    pass

@dataclass(frozen=True)
class ExportTaskUpdated(ExportHistoryEvent):
    pass

def event_task_created(task: "ExportTask", actor_id: Optional[int] = None) -> ExportTaskCreated:
    return ExportTaskCreated(
        actor_admin_id=actor_id,
        target_id=str(task.task_id),
        target_type=AuditTargetTypeEnum.SYSTEM.value,
        action=AuditActionEnum.CREATE.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={
            "type": task.export_type,
            "status": task.status,
            "user_id": task.user_id,
        },
    )

def event_task_updated(task: "ExportTask", actor_id: Optional[int] = None) -> ExportTaskUpdated:
    return ExportTaskUpdated(
        actor_admin_id=actor_id,
        target_id=str(task.task_id),
        target_type=AuditTargetTypeEnum.SYSTEM.value,
        action=AuditActionEnum.UPDATE.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={
            "status": task.status,
            "progress": task.progress,
        },
    )
