from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from app.application.organizations.dto.request.filters import OrganizationFilters
from app.domain.enums import OrganizationStatusEnum
from app.domain.organizations.entities import Organization


class OrganizationReader(ABC):
    """Interface for reading organization data."""

    @abstractmethod
    async def get_by_id(
        self, org_id: int, include_inactive: bool = False
    ) -> Optional[Organization]:
        """Get organization by ID.

        Args:
            org_id: The organization ID
            include_inactive: If True, also returns inactive organizations
        """
        ...

    @abstractmethod
    async def get_by_id_any_status(self, org_id: int) -> Optional[Organization]:
        """Get organization by ID regardless of status.

        This method is specifically for operations that need to fetch
        organizations in any status like activation, deactivation, etc.
        """
        ...

    @abstractmethod
    async def get_by_id_including_deleted(self, org_id: int) -> Optional[Organization]:
        """Get organization by ID including soft-deleted ones."""
        ...

    @abstractmethod
    async def get_by_name(self, name: str) -> Optional[Organization]:
        """Get organization by name."""
        ...

    @abstractmethod
    async def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
        include_inactive: bool = False,
        include_deleted: bool = False,
        status: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        search: Optional[str] = None,
    ) -> List[Organization]:
        """Get all organizations with pagination.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            include_inactive: If True, also returns inactive organizations
            include_deleted: If True, also returns deleted organizations
            status: Filter by specific status
            sort_by: Field to sort by
            sort_order: Sort direction ('asc' or 'desc')
        """
        ...

    @abstractmethod
    async def get_by_external_ref(self, external_ref: str) -> Optional[Organization]:
        """Get organization by external reference."""
        ...

    @abstractmethod
    async def search(
        self,
        query: str,
        filters: OrganizationFilters,
        skip: int = 0,
        limit: int = 50,
    ) -> List[Organization]:
        """Search organizations by query text with filters."""
        ...


class OrganizationWriter(ABC):
    """Interface for writing organization data."""

    @abstractmethod
    async def create(self, organization: Organization) -> Organization:
        """Create a new organization."""
        ...

    @abstractmethod
    async def update(self, organization: Organization) -> Organization:
        """Update organization."""
        ...

    @abstractmethod
    async def soft_delete(self, org_id: int) -> bool:
        """Soft delete an organization."""
        ...

    @abstractmethod
    async def restore(self, org_id: int) -> Optional[Organization]:
        """Restore a soft-deleted organization."""
        ...

    @abstractmethod
    async def delete(self, org_id: int) -> bool:
        """Permanently delete an organization."""
        ...

    @abstractmethod
    async def activate(self, org_id: int) -> Optional[Organization]:
        """Activate an organization.

        Transitions: APPROVED/INACTIVE/SUSPENDED -> ACTIVE
        """
        ...

    @abstractmethod
    async def deactivate(self, org_id: int) -> Optional[Organization]:
        """Deactivate an organization.

        Transitions: ACTIVE -> INACTIVE
        """
        ...

    @abstractmethod
    async def approve(self, org_id: int) -> Optional[Organization]:
        """Approve a pending organization.

        Transitions: PENDING -> APPROVED
        """
        ...

    @abstractmethod
    async def suspend(
        self, org_id: int, reason: Optional[str] = None
    ) -> Optional[Organization]:
        """Suspend an active organization.

        Transitions: ACTIVE -> SUSPENDED
        """
        ...

    @abstractmethod
    async def reject(
        self, org_id: int, reason: Optional[str] = None
    ) -> Optional[Organization]:
        """Reject a pending organization.

        Transitions: PENDING -> REJECTED
        """
        ...


class OrganizationValidator(ABC):
    """Interface for validating organization data."""

    @abstractmethod
    async def exists(self, org_id: int) -> bool:
        """Check if organization exists."""
        ...

    @abstractmethod
    async def exists_by_name(self, name: str) -> bool:
        """Check if organization exists by name."""
        ...


class OrganizationCounter(ABC):
    """Interface for counting organization data."""

    @abstractmethod
    async def count(self) -> int:
        """Count total organizations."""
        ...

    @abstractmethod
    async def count_active(self) -> int:
        """Count active organizations."""
        ...

    @abstractmethod
    async def count_by_status(self, status: OrganizationStatusEnum) -> int:
        """Count organizations by status."""
        ...


class OrganizationRepository(
    OrganizationReader, OrganizationWriter, OrganizationValidator, OrganizationCounter
):
    """Combined organization repository interface."""

    pass
