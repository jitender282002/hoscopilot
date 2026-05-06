from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional, List

from app.domain.org_users.entities import Invitation


class InvitationReader(ABC):
    """Interface for reading invitation data."""

    @abstractmethod
    async def get_by_token(self, token: str) -> Optional[Invitation]:
        """Get invitation by token."""
        ...

    @abstractmethod
    async def get_by_id(self, invitation_id: int) -> Optional[Invitation]:
        """Get invitation by ID."""
        ...

    @abstractmethod
    async def get_by_email_and_org(
        self, email: str, organization_id: int
    ) -> Optional[Invitation]:
        """Get pending invitation by email and organization."""
        ...

    @abstractmethod
    async def get_pending_by_organization(
        self, organization_id: int
    ) -> List[Invitation]:
        """Get all pending invitations for an organization."""
        ...


class InvitationWriter(ABC):
    """Interface for writing invitation data."""

    @abstractmethod
    async def create(
        self,
        email: str,
        role: str,
        organization_id: int,
        permissions: List[str],
        invited_by: Optional[int],
        expires_in_hours: int,
    ) -> Invitation:
        """Create a new invitation."""
        ...

    @abstractmethod
    async def mark_as_accepted(self, token: str) -> Optional[Invitation]:
        """Mark invitation as accepted."""
        ...

    @abstractmethod
    async def mark_as_expired(self) -> List[Invitation]:
        """Mark expired invitations as expired."""
        ...

    @abstractmethod
    async def delete(self, invitation_id: int) -> bool:
        """Delete an invitation."""
        ...

    @abstractmethod
    async def revoke(self, token: str) -> Optional[Invitation]:
        """Revoke an invitation."""
        ...

    @abstractmethod
    async def update(self, invitation_id: int, token: str) -> Optional[Invitation]:
        """Update an invitation."""
        ...

    @abstractmethod
    async def reinvite(
        self, invitation_id: int, new_token: str, expires_in_hours: int
    ) -> Optional[Invitation]:
        """Re-invite an existing invitation with new token and expiration."""
        ...


class InvitationRepository(InvitationReader, InvitationWriter):
    """Combined invitation repository interface."""

    pass
