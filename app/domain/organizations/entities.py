from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Optional, List

from app.domain.enums import OrganizationStatusEnum
from app.domain.organizations.events import (
    OrganizationCreated,
    OrganizationActivated,
    OrganizationDeactivated,
    OrganizationUpdated,
    OrganizationDeleted,
    OrganizationRestored,
    OrganizationApproved,
    OrganizationSuspended,
    OrganizationRejected,
)
from app.domain.organizations.exceptions import (
    OrganizationNameEmptyError,
    OrganizationAlreadyDeletedError,
    OrganizationNotDeletedError,
    InvalidOrganizationOperationError,
)
from app.domain.shared.mixins.timestamps import utcnow, TimestampMixin


@dataclass(frozen=True, slots=True)
class Organization(TimestampMixin):
    """Organization domain entity with immutable design.

    Supports the following status workflow:
        PENDING -> APPROVED -> ACTIVE -> INACTIVE
                           -> SUSPENDED
        PENDING -> REJECTED
    """

    name: str

    id: Optional[int] = None
    external_ref: Optional[str] = None
    status: OrganizationStatusEnum = OrganizationStatusEnum.PENDING
    is_deleted: bool = False
    user_count: int = 0

    # Soft delete
    deleted_at: Optional[datetime] = None
    deleted_by_admin_id: Optional[int] = None
    restored_at: Optional[datetime] = None

    # Audit
    created_by: Optional[int] = None
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)
    updated_by: Optional[int] = None

    _events: List = field(default_factory=list, compare=False)

    @property
    def is_active(self) -> bool:
        """Check if organization is active based on status.

        This is a computed property derived from status.
        """
        return self.status == OrganizationStatusEnum.ACTIVE

    def patch(self, **fields) -> "Organization":
        """Partial immutable update like PATCH semantics."""
        return replace(self, updated_at=utcnow(), **fields)

    def collect_event(self, event) -> None:
        self._events.append(event)

    def pull_events(self) -> list:
        events = self._events.copy()
        self._events.clear()
        return events

    @classmethod
    def create(
        cls,
        name: str,
        external_ref: Optional[str] = None,
        created_by: Optional[int] = None,
        actor_id: Optional[int] = None,
        auto_approve: bool = False,
    ) -> tuple[Organization, OrganizationCreated]:
        """Create a new organization."""
        if not name or not name.strip():
            raise OrganizationNameEmptyError()

        initial_status = OrganizationStatusEnum.ACTIVE

        org = cls(
            name=name.strip(),
            external_ref=external_ref,
            status=initial_status,
            created_by=created_by,
        )

        event = OrganizationCreated(
            organization_id=org.id,
            name=org.name,
            external_ref=org.external_ref,
            created_by=created_by,
            actor_id=actor_id,
        )

        org.collect_event(event)
        return org, event

    def approve(
        self, actor_id: Optional[int] = None
    ) -> tuple["Organization", OrganizationApproved]:
        """Approve a pending organization."""
        if not self.status.can_be_approved():
            raise InvalidOrganizationOperationError(
                f"Cannot approve organization with status '{self.status.value}'. Must be in PENDING status."
            )

        org = self.patch(status=OrganizationStatusEnum.APPROVED, updated_by=actor_id)

        event = OrganizationApproved(
            organization_id=self.id,
            name=self.name,
            actor_id=actor_id,
        )

        org.collect_event(event)
        return org, event

    def reject(
        self, actor_id: Optional[int] = None, reason: Optional[str] = None
    ) -> tuple["Organization", OrganizationRejected]:
        """Reject a pending organization."""
        if not self.status.can_be_rejected():
            raise InvalidOrganizationOperationError(
                f"Cannot reject organization with status '{self.status.value}'. Must be in PENDING status."
            )

        org = self.patch(status=OrganizationStatusEnum.REJECTED, updated_by=actor_id)

        event = OrganizationRejected(
            organization_id=self.id,
            name=self.name,
            actor_id=actor_id,
            reason=reason,
        )

        org.collect_event(event)
        return org, event

    def activate(
        self, actor_id: Optional[int] = None
    ) -> tuple["Organization", OrganizationActivated]:
        """Activate organization."""
        if not self.status.can_be_activated():
            raise InvalidOrganizationOperationError(
                f"Cannot activate organization with status '{self.status.value}'. "
                f"Must be in APPROVED, INACTIVE, or SUSPENDED status."
            )

        org = self.patch(status=OrganizationStatusEnum.ACTIVE, updated_by=actor_id)

        event = OrganizationActivated(
            organization_id=self.id,
            name=self.name,
            actor_id=actor_id,
        )

        org.collect_event(event)
        return org, event

    def deactivate(
        self, actor_id: Optional[int] = None, reason: Optional[str] = None
    ) -> tuple["Organization", OrganizationDeactivated]:
        """Deactivate organization."""
        if not self.status.can_be_deactivated():
            raise InvalidOrganizationOperationError(
                f"Cannot deactivate organization with status '{self.status.value}'. "
                f"Must be in ACTIVE status."
            )

        org = self.patch(status=OrganizationStatusEnum.INACTIVE, updated_by=actor_id)

        event = OrganizationDeactivated(
            organization_id=self.id,
            name=self.name,
            actor_id=actor_id,
            reason=reason,
        )

        org.collect_event(event)
        return org, event

    def suspend(
        self, actor_id: Optional[int] = None, reason: Optional[str] = None
    ) -> tuple["Organization", OrganizationSuspended]:
        """Suspend organization."""
        if not self.status.can_be_suspended():
            raise InvalidOrganizationOperationError(
                f"Cannot suspend organization with status '{self.status.value}'. "
                f"Must be in ACTIVE status."
            )

        org = self.patch(status=OrganizationStatusEnum.SUSPENDED, updated_by=actor_id)

        event = OrganizationSuspended(
            organization_id=self.id,
            name=self.name,
            actor_id=actor_id,
            reason=reason,
        )

        org.collect_event(event)
        return org, event

    def update_name(
        self, name: str, actor_id: Optional[int] = None
    ) -> tuple[Organization, OrganizationUpdated]:
        """Update organization name."""
        if not name or not name.strip():
            raise OrganizationNameEmptyError()

        old_name = self.name
        org = self.patch(name=name.strip(), updated_by=actor_id)

        event = OrganizationUpdated(
            organization_id=self.id,
            name=org.name,
            old_name=old_name,
            actor_id=actor_id,
        )

        org.collect_event(event)
        return org, event

    def update_external_ref(
        self, external_ref: Optional[str], actor_id: Optional[int] = None
    ) -> tuple[Organization, OrganizationUpdated]:
        """Update organization external reference."""
        old_external_ref = self.external_ref
        org = self.patch(external_ref=external_ref, updated_by=actor_id)

        event = OrganizationUpdated(
            organization_id=self.id,
            name=self.name,
            external_ref=external_ref,
            old_external_ref=old_external_ref,
            actor_id=actor_id,
        )

        org.collect_event(event)
        return org, event

    def is_operational(self) -> bool:
        """Check if organization is operational (active and not deleted)."""
        return self.status == OrganizationStatusEnum.ACTIVE and not self.is_deleted

    def soft_delete(
        self, actor_id: Optional[int] = None
    ) -> tuple["Organization", OrganizationDeleted]:
        """Soft delete organization."""
        if self.is_deleted:
            raise OrganizationAlreadyDeletedError(self.id if self.id else 0)

        org = self.patch(
            is_deleted=True,
            deleted_at=utcnow(),
            deleted_by_admin_id=actor_id,
            status=OrganizationStatusEnum.INACTIVE,
        )

        event = OrganizationDeleted(
            organization_id=self.id,
            name=self.name,
            actor_id=actor_id,
        )

        org.collect_event(event)
        return org, event

    def restore(
        self, actor_id: Optional[int] = None
    ) -> tuple["Organization", OrganizationRestored]:
        """Restore deleted organization."""
        if not self.is_deleted:
            raise OrganizationNotDeletedError(self.id if self.id else 0)

        org = self.patch(
            is_deleted=False,
            deleted_at=None,
            deleted_by_admin_id=None,
            restored_at=utcnow(),
            status=OrganizationStatusEnum.APPROVED,  # Restore to APPROVED, needs activation
        )

        event = OrganizationRestored(
            organization_id=self.id,
            name=self.name,
            actor_id=actor_id,
        )

        org.collect_event(event)
        return org, event
