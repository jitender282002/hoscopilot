"""Organization Memberships Domain Entities."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from app.domain.shared.value_objects.base import ValueObject


class MembershipRole(str, Enum):
    ADMIN = "admin"
    MANAGER = "manager"
    MEMBER = "member"
    VIEWER = "viewer"


class MembershipStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    PENDING = "pending"


class OrgUserId(ValueObject[int]):
    """Organization user ID value object."""

    def __init__(self, value: int):
        if not isinstance(value, int) or value <= 0:
            raise ValueError("Organization user ID must be a positive integer")
        super().__init__(value)


class OrganizationId(ValueObject[int]):
    """Organization ID value object."""

    def __init__(self, value: int):
        if not isinstance(value, int) or value <= 0:
            raise ValueError("Organization ID must be a positive integer")
        super().__init__(value)


class OrganizationMembership:
    """Organization membership entity."""

    def __init__(
        self,
        org_user_id: OrgUserId,
        organization_id: OrganizationId,
        role: MembershipRole,
        status: MembershipStatus = MembershipStatus.ACTIVE,
        joined_at: Optional[datetime] = None,
        id: Optional[int] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
    ):
        self.id = id
        self._org_user_id = org_user_id
        self._organization_id = organization_id
        self._role = role
        self._status = status
        self.joined_at = joined_at or datetime.now(timezone.utc)
        self.created_at = created_at or datetime.now(timezone.utc)
        self.updated_at = updated_at or datetime.now(timezone.utc)

    @property
    def org_user_id(self) -> int:
        return self._org_user_id.value

    @property
    def organization_id(self) -> int:
        return self._organization_id.value

    @property
    def role(self) -> MembershipRole:
        return self._role

    @property
    def status(self) -> MembershipStatus:
        return self._status

    def change_role(self, new_role: MembershipRole) -> None:
        """Change the membership role."""
        if new_role == self._role:
            return

        self._role = new_role
        self.updated_at = datetime.now(timezone.utc)

    def activate(self) -> None:
        """Activate the membership."""
        if self._status == MembershipStatus.ACTIVE:
            return

        self._status = MembershipStatus.ACTIVE
        self.updated_at = datetime.now(timezone.utc)

    def deactivate(self) -> None:
        """Deactivate the membership."""
        if self._status == MembershipStatus.INACTIVE:
            return

        self._status = MembershipStatus.INACTIVE
        self.updated_at = datetime.now(timezone.utc)

    def suspend(self) -> None:
        """Suspend the membership."""
        if self._status == MembershipStatus.SUSPENDED:
            return

        self._status = MembershipStatus.SUSPENDED
        self.updated_at = datetime.now(timezone.utc)

    def is_active(self) -> bool:
        """Check if membership is active."""
        return self._status == MembershipStatus.ACTIVE

    def can_manage(self) -> bool:
        """Check if user can manage the organization."""
        return self._role in [MembershipRole.ADMIN, MembershipRole.MANAGER]

    def can_view(self) -> bool:
        """Check if user can view the organization."""
        return self._status != MembershipStatus.SUSPENDED

    def to_dict(self) -> dict:
        """Convert membership to dictionary representation."""
        return {
            "id": self.id,
            "org_user_id": self.org_user_id,
            "organization_id": self.organization_id,
            "role": self.role.value,
            "status": self.status.value,
            "joined_at": self.joined_at,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }
