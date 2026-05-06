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
class EHRIntegrationEvent(DomainAuditEvent):
    """Base event for EHR integrations."""
    occurred_at: datetime = field(default_factory=utcnow)
    old_data: Dict[str, Any] | None = None
    new_data: Dict[str, Any] | None = None


@dataclass(frozen=True)
class EhrIntegrationCreated(EHRIntegrationEvent):
    """Raised when an EHR Integration is created."""
    pass


@dataclass(frozen=True)
class EhrIntegrationUpdated(EHRIntegrationEvent):
    """Raised when an EHR Integration is updated."""
    pass


@dataclass(frozen=True)
class EhrIntegrationDeleted(EHRIntegrationEvent):
    """Raised when an EHR Integration is deleted."""
    pass


def event_integration_created(
    integration_id: str, 
    organization_id: str, 
    provider: str, 
    actor_id: str, # Using str for actor_id as it might be org user or admin
    data: Dict[str, Any]
) -> EhrIntegrationCreated:
    return EhrIntegrationCreated(
        target_id=integration_id,
        target_type=AuditTargetTypeEnum.EHR_INTEGRATION.value,
        action=AuditActionEnum.CREATE.value,
        severity=AuditSeverityEnum.INFO.value,
        actor_org_user_id=actor_id if not actor_id.isdigit() else None, 
        actor_admin_id=int(actor_id) if actor_id.isdigit() else None,
        new_data=data,
        old_data=None  # Explicitly set old_data to None for creation
    )


def event_integration_updated(
    integration_id: str,
    actor_id: str,
    old_data: Dict[str, Any],
    new_data: Dict[str, Any]
) -> EhrIntegrationUpdated:
    return EhrIntegrationUpdated(
        target_id=integration_id,
        target_type=AuditTargetTypeEnum.EHR_INTEGRATION.value,
        action=AuditActionEnum.UPDATE.value,
        severity=AuditSeverityEnum.INFO.value,
        actor_org_user_id=actor_id if not actor_id.isdigit() else None,
        actor_admin_id=int(actor_id) if actor_id.isdigit() else None,
        old_data=old_data,
        new_data=new_data
    )


def event_integration_deleted(
    integration_id: str,
    actor_id: str,
    deleted_data: Dict[str, Any]
) -> EhrIntegrationDeleted:
    return EhrIntegrationDeleted(
        target_id=integration_id,
        target_type=AuditTargetTypeEnum.EHR_INTEGRATION.value,
        action=AuditActionEnum.DELETE.value,
        severity=AuditSeverityEnum.WARNING.value, # Deletion is high severity
        actor_org_user_id=actor_id if not actor_id.isdigit() else None,
        actor_admin_id=int(actor_id) if actor_id.isdigit() else None,
        old_data=deleted_data,
        new_data=None 
    )
