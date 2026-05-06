"""Organization Memberships Domain Repository Interfaces."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from app.domain.org_memberships.entities import (
    OrganizationMembership,
    MembershipRole,
    MembershipStatus,
)


class OrgMembershipReader(ABC):
    """Interface for reading organization memberships."""

    @abstractmethod
    async def get_by_id(self, membership_id: int) -> Optional[OrganizationMembership]:
        """Get a membership by ID."""
        pass

    @abstractmethod
    async def get_by_org_user_and_org(self, org_user_id: int, organization_id: int) -> Optional[OrganizationMembership]:
        """Get a membership by org user and organization."""
        pass

    @abstractmethod
    async def get_by_organization(self, organization_id: int) -> List[OrganizationMembership]:
        """Get all memberships for an organization."""
        pass

    @abstractmethod
    async def get_by_org_user(self, org_user_id: int) -> List[OrganizationMembership]:
        """Get all memberships for an org user."""
        pass

    @abstractmethod
    async def get_active_memberships(self, organization_id: int) -> List[OrganizationMembership]:
        """Get all active memberships for an organization."""
        pass


class OrgMembershipWriter(ABC):
    """Interface for writing organization memberships."""

    @abstractmethod
    async def create(self, membership: OrganizationMembership) -> OrganizationMembership:
        """Create a new organization membership."""
        pass

    @abstractmethod
    async def update(self, membership: OrganizationMembership) -> OrganizationMembership:
        """Update an existing organization membership."""
        pass

    @abstractmethod
    async def delete(self, membership_id: int) -> bool:
        """Delete an organization membership by ID."""
        pass


class OrgMembershipValidator(ABC):
    """Interface for validating organization memberships."""

    @abstractmethod
    async def exists_by_org_user_and_org(self, org_user_id: int, organization_id: int) -> bool:
        """Check if a membership exists for org user and organization."""
        pass

    @abstractmethod
    async def validate_membership_uniqueness(
        self,
        org_user_id: int,
        organization_id: int,
        exclude_id: Optional[int] = None
    ) -> bool:
        """Validate that a membership is unique for org user and organization."""
        pass

    @abstractmethod
    async def validate_org_user_exists(self, org_user_id: int) -> bool:
        """Validate that an org user exists."""
        pass

    @abstractmethod
    async def validate_organization_exists(self, organization_id: int) -> bool:
        """Validate that an organization exists."""
        pass


class OrgMembershipRepository(
    OrgMembershipReader,
    OrgMembershipWriter,
    OrgMembershipValidator
):
    """Combined organization membership repository interface."""

    @abstractmethod
    async def list_all(
        self,
        page: int = 1,
        limit: int = 20,
        organization_id: Optional[int] = None,
        role: Optional[MembershipRole] = None,
        status: Optional[MembershipStatus] = None,
    ) -> tuple[List[OrganizationMembership], int]:
        """List all memberships with pagination and filtering."""
        pass

    @abstractmethod
    async def get_membership_count(self, organization_id: int) -> int:
        """Get total membership count for an organization."""
        pass

    @abstractmethod
    async def get_active_membership_count(self, organization_id: int) -> int:
        """Get active membership count for an organization."""
        pass

    @abstractmethod
    async def get_roles(self) -> List[MembershipRole]:
        """Get all available membership roles."""
        pass

    @abstractmethod
    async def get_statuses(self) -> List[MembershipStatus]:
        """Get all available membership statuses."""
        pass
