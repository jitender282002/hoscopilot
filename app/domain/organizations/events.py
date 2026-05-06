from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from app.domain.enums.audit import (
    AuditTargetTypeEnum,
    AuditActionEnum,
    AuditSeverityEnum,
)
from app.domain.shared.events import DomainAuditEvent


@dataclass(frozen=True)
class OrganizationCreated(DomainAuditEvent):
    """Event raised when an organization is created."""

    organization_id: Optional[int] = None
    name: str = ""
    external_ref: Optional[str] = None
    created_by: Optional[int] = None
    actor_id: Optional[int] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "target_type", AuditTargetTypeEnum.ORGANIZATION.value)
        object.__setattr__(
            self, "target_id", str(self.organization_id) if self.organization_id else ""
        )
        object.__setattr__(self, "action", AuditActionEnum.CREATE.value)
        object.__setattr__(self, "severity", AuditSeverityEnum.INFO.value)
        object.__setattr__(self, "actor_admin_id", self.actor_id or self.created_by)


@dataclass(frozen=True)
class OrganizationActivated(DomainAuditEvent):
    """Event raised when an organization is activated."""

    organization_id: Optional[int] = None
    name: str = ""
    actor_id: Optional[int] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "target_type", AuditTargetTypeEnum.ORGANIZATION.value)
        object.__setattr__(
            self, "target_id", str(self.organization_id) if self.organization_id else ""
        )
        object.__setattr__(
            self, "action", AuditActionEnum.ORGANIZATION_STATUS_CHANGE.value
        )
        object.__setattr__(self, "severity", AuditSeverityEnum.INFO.value)
        object.__setattr__(self, "actor_admin_id", self.actor_id)


@dataclass(frozen=True)
class OrganizationDeactivated(DomainAuditEvent):
    """Event raised when an organization is deactivated."""

    organization_id: Optional[int] = None
    name: str = ""
    actor_id: Optional[int] = None
    reason: Optional[str] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "target_type", AuditTargetTypeEnum.ORGANIZATION.value)
        object.__setattr__(
            self, "target_id", str(self.organization_id) if self.organization_id else ""
        )
        object.__setattr__(
            self, "action", AuditActionEnum.ORGANIZATION_STATUS_CHANGE.value
        )
        object.__setattr__(self, "severity", AuditSeverityEnum.WARNING.value)
        object.__setattr__(self, "actor_admin_id", self.actor_id)


@dataclass(frozen=True)
class OrganizationUpdated(DomainAuditEvent):
    """Event raised when an organization is updated."""

    organization_id: Optional[int] = None
    name: str = ""
    old_name: Optional[str] = None
    external_ref: Optional[str] = None
    old_external_ref: Optional[str] = None
    old_data: Optional[dict] = None
    new_data: Optional[dict] = None
    actor_id: Optional[int] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "target_type", AuditTargetTypeEnum.ORGANIZATION.value)
        object.__setattr__(
            self, "target_id", str(self.organization_id) if self.organization_id else ""
        )
        object.__setattr__(self, "action", AuditActionEnum.ORGANIZATION_UPDATED.value)
        object.__setattr__(self, "severity", AuditSeverityEnum.INFO.value)
        object.__setattr__(self, "actor_admin_id", self.actor_id)


@dataclass(frozen=True)
class OrganizationDeleted(DomainAuditEvent):
    """Event raised when an organization is deleted."""

    organization_id: Optional[int] = None
    name: str = ""
    actor_id: Optional[int] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "target_type", AuditTargetTypeEnum.ORGANIZATION.value)
        object.__setattr__(
            self, "target_id", str(self.organization_id) if self.organization_id else ""
        )
        object.__setattr__(self, "action", AuditActionEnum.DELETE.value)
        object.__setattr__(self, "severity", AuditSeverityEnum.CRITICAL.value)
        object.__setattr__(self, "actor_admin_id", self.actor_id)


@dataclass(frozen=True)
class OrganizationRestored(DomainAuditEvent):
    """Event raised when an organization is restored."""

    organization_id: Optional[int] = None
    name: str = ""
    actor_id: Optional[int] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "target_type", AuditTargetTypeEnum.ORGANIZATION.value)
        object.__setattr__(
            self, "target_id", str(self.organization_id) if self.organization_id else ""
        )
        object.__setattr__(self, "action", AuditActionEnum.CREATE.value)
        object.__setattr__(self, "severity", AuditSeverityEnum.INFO.value)
        object.__setattr__(self, "actor_admin_id", self.actor_id)


@dataclass(frozen=True)
class OrganizationApproved(DomainAuditEvent):
    """Event raised when an organization is approved."""

    organization_id: Optional[int] = None
    name: str = ""
    actor_id: Optional[int] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "target_type", AuditTargetTypeEnum.ORGANIZATION.value)
        object.__setattr__(
            self, "target_id", str(self.organization_id) if self.organization_id else ""
        )
        object.__setattr__(
            self, "action", AuditActionEnum.ORGANIZATION_STATUS_CHANGE.value
        )
        object.__setattr__(self, "severity", AuditSeverityEnum.INFO.value)
        object.__setattr__(self, "actor_admin_id", self.actor_id)


@dataclass(frozen=True)
class OrganizationSuspended(DomainAuditEvent):
    """Event raised when an organization is suspended."""

    organization_id: Optional[int] = None
    name: str = ""
    actor_id: Optional[int] = None
    reason: Optional[str] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "target_type", AuditTargetTypeEnum.ORGANIZATION.value)
        object.__setattr__(
            self, "target_id", str(self.organization_id) if self.organization_id else ""
        )
        object.__setattr__(
            self, "action", AuditActionEnum.ORGANIZATION_STATUS_CHANGE.value
        )
        object.__setattr__(self, "severity", AuditSeverityEnum.WARNING.value)
        object.__setattr__(self, "actor_admin_id", self.actor_id)


@dataclass(frozen=True)
class OrganizationRejected(DomainAuditEvent):
    """Event raised when an organization is rejected."""

    organization_id: Optional[int] = None
    name: str = ""
    actor_id: Optional[int] = None
    reason: Optional[str] = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "target_type", AuditTargetTypeEnum.ORGANIZATION.value)
        object.__setattr__(
            self, "target_id", str(self.organization_id) if self.organization_id else ""
        )
        object.__setattr__(
            self, "action", AuditActionEnum.ORGANIZATION_STATUS_CHANGE.value
        )
        object.__setattr__(self, "severity", AuditSeverityEnum.CRITICAL.value)
        object.__setattr__(self, "actor_admin_id", self.actor_id)


# Factory functions for event creation
def create_organization_created_event(
    organization_id: Optional[int],
    name: str,
    external_ref: Optional[str],
    created_by: Optional[int],
    actor_id: Optional[int] = None,
) -> OrganizationCreated:
    """Create OrganizationCreated event."""
    return OrganizationCreated(
        organization_id=organization_id,
        name=name,
        external_ref=external_ref,
        created_by=created_by,
        actor_id=actor_id,
    )


def create_organization_updated_event(
    organization_id: Optional[int],
    name: str,
    old_data: Optional[dict] = None,
    new_data: Optional[dict] = None,
    actor_id: Optional[int] = None,
) -> OrganizationUpdated:
    """Create OrganizationUpdated event."""
    return OrganizationUpdated(
        organization_id=organization_id,
        name=name,
        old_data=old_data,
        new_data=new_data,
        actor_id=actor_id,
    )


def create_organization_deleted_event(
    organization_id: Optional[int],
    name: str,
    actor_id: Optional[int] = None,
) -> OrganizationDeleted:
    """Create OrganizationDeleted event."""
    return OrganizationDeleted(
        organization_id=organization_id,
        name=name,
        actor_id=actor_id,
    )
