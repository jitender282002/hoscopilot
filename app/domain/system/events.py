from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING

from app.domain.shared.events import DomainAuditEvent
from app.domain.shared.mixins.timestamps import utcnow

if TYPE_CHECKING:
    pass


# ------------------------------------------------------------
# Base System Event (inherits DomainAuditEvent)
# ------------------------------------------------------------


@dataclass(frozen=True)
class SystemEvent(DomainAuditEvent):
    """Base class for all system events."""

    occurred_at: datetime = field(default_factory=utcnow)


# ------------------------------------------------------------
# Specific domain events
# ------------------------------------------------------------


@dataclass(frozen=True)
class SystemCleanupPerformed(SystemEvent):
    """Raised when a system cleanup operation is performed."""

    cleanup_type: str | None = None  # audit_logs, cache, temp_files, etc.
    records_processed: int | None = None
    records_deleted: int | None = None
    duration_seconds: float | None = None


@dataclass(frozen=True)
class SystemMaintenanceStarted(SystemEvent):
    """Raised when system maintenance starts."""

    maintenance_type: str | None = None
    scheduled_duration_minutes: int | None = None


@dataclass(frozen=True)
class SystemMaintenanceCompleted(SystemEvent):
    """Raised when system maintenance completes."""

    maintenance_type: str | None = None
    duration_seconds: float | None = None
    success: bool = True


@dataclass(frozen=True)
class SystemBackupPerformed(SystemEvent):
    """Raised when a system backup is performed."""

    backup_type: str | None = None  # full, incremental, etc.
    backup_size_bytes: int | None = None
    backup_path: str | None = None
    success: bool = True


@dataclass(frozen=True)
class SystemErrorOccurred(SystemEvent):
    """Raised when a system error occurs."""

    error_type: str | None = None
    error_message: str | None = None
    component: str | None = None
    severity: str = "error"


# ------------------------------------------------------------
# Event factory functions
# ------------------------------------------------------------


def event_cleanup_performed(
    cleanup_type: str,
    records_processed: int = 0,
    records_deleted: int = 0,
    duration_seconds: float = 0.0,
    actor_id: int | None = None,
) -> SystemCleanupPerformed:
    """Create a system cleanup event."""
    return SystemCleanupPerformed(
        actor_admin_id=actor_id,
        target_type="system",
        target_id=f"cleanup_{cleanup_type}",
        action="cleanup",
        severity="info",
        cleanup_type=cleanup_type,
        records_processed=records_processed,
        records_deleted=records_deleted,
        duration_seconds=duration_seconds,
    )


def event_maintenance_started(
    maintenance_type: str,
    scheduled_duration_minutes: int | None = None,
    actor_id: int | None = None,
) -> SystemMaintenanceStarted:
    """Create a maintenance started event."""
    return SystemMaintenanceStarted(
        actor_admin_id=actor_id,
        target_type="system",
        target_id=f"maintenance_{maintenance_type}",
        action="maintenance_started",
        severity="info",
        maintenance_type=maintenance_type,
        scheduled_duration_minutes=scheduled_duration_minutes,
    )


def event_maintenance_completed(
    maintenance_type: str,
    duration_seconds: float = 0.0,
    success: bool = True,
    actor_id: int | None = None,
) -> SystemMaintenanceCompleted:
    """Create a maintenance completed event."""
    return SystemMaintenanceCompleted(
        actor_admin_id=actor_id,
        target_type="system",
        target_id=f"maintenance_{maintenance_type}",
        action="maintenance_completed",
        severity="info" if success else "error",
        maintenance_type=maintenance_type,
        duration_seconds=duration_seconds,
        success=success,
    )


def event_backup_performed(
    backup_type: str,
    backup_size_bytes: int = 0,
    backup_path: str | None = None,
    success: bool = True,
    actor_id: int | None = None,
) -> SystemBackupPerformed:
    """Create a backup performed event."""
    return SystemBackupPerformed(
        actor_admin_id=actor_id,
        target_type="system",
        target_id=f"backup_{backup_type}",
        action="backup",
        severity="info" if success else "error",
        backup_type=backup_type,
        backup_size_bytes=backup_size_bytes,
        backup_path=backup_path,
        success=success,
    )


def event_error_occurred(
    error_type: str,
    error_message: str,
    component: str | None = None,
    actor_id: int | None = None,
) -> SystemErrorOccurred:
    """Create a system error event."""
    return SystemErrorOccurred(
        actor_admin_id=actor_id,
        target_type="system",
        target_id=f"error_{error_type}",
        action="error",
        severity="error",
        error_type=error_type,
        error_message=error_message,
        component=component,
    )
