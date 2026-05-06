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
    from app.domain.org_roles.entities import OrgRole


# ------------------------------------------------------------
# Base OrgRole Event (inherits DomainAuditEvent)
# ------------------------------------------------------------
@dataclass(frozen=True)
class OrgRoleEvent(DomainAuditEvent):
    organization_id: int | None = None
    old_data: Dict[str, Any] | None = None
    new_data: Dict[str, Any] | None = None
    occurred_at: datetime = field(default_factory=utcnow)


# ------------------------------------------------------------
# Specific domain events
# ------------------------------------------------------------

@dataclass(frozen=True)
class OrgRoleCreated(OrgRoleEvent):
    """Raised when a new OrgRole is created."""
    pass


@dataclass(frozen=True)
class OrgRoleUpdated(OrgRoleEvent):
    """Raised when an OrgRole is updated."""
    pass


@dataclass(frozen=True)
class OrgRoleDeleted(OrgRoleEvent):
    """Raised when an OrgRole is deleted."""
    pass


def event_org_role_created(role: OrgRole, actor_id: int | None = None) -> OrgRoleCreated:
    return OrgRoleCreated(
        actor_org_user_id=actor_id,
        organization_id=role.organization_id,
        target_id=str(role.id),
        target_type=AuditTargetTypeEnum.ORG_ROLE.value,
        action=AuditActionEnum.CREATE.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={
            "name": role.name,
            "permissions": role.permissions,
        },
    )


def event_org_role_updated(
    role: OrgRole, 
    actor_id: int | None,
    old_data: Dict[str, Any],
    new_data: Dict[str, Any]
) -> OrgRoleUpdated:
    return OrgRoleUpdated(
        actor_org_user_id=actor_id,
        organization_id=role.organization_id,
        target_id=str(role.id),
        target_type=AuditTargetTypeEnum.ORG_ROLE.value,
        action=AuditActionEnum.UPDATE.value,
        severity=AuditSeverityEnum.INFO.value,
        old_data=old_data,
        new_data=new_data,
    )


def event_org_role_deleted(role: OrgRole, actor_id: int | None = None) -> OrgRoleDeleted:
    return OrgRoleDeleted(
        actor_org_user_id=actor_id,
        organization_id=role.organization_id,
        target_id=str(role.id),
        target_type=AuditTargetTypeEnum.ORG_ROLE.value,
        action=AuditActionEnum.DELETE.value,
        severity=AuditSeverityEnum.WARNING.value,
        new_data={"deleted_at": str(utcnow())},
    )
