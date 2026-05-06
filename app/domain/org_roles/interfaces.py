from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from app.application.org_roles.dto.response import OrgRoleResponseDTO


class OrgRoleRepository(ABC):
    """Repository interface for OrgRole entities."""

    @abstractmethod
    async def create(self, org_role_data: dict) -> OrgRoleResponseDTO:
        """Create a new org role."""
        pass

    @abstractmethod
    async def get_by_id(self, role_id: int) -> Optional[OrgRoleResponseDTO]:
        """Get org role by ID."""
        pass

    @abstractmethod
    async def list(self, organization_id: int) -> List[OrgRoleResponseDTO]:
        """List all org roles for an organization."""
        pass

    @abstractmethod
    async def update(self, role_id: int, update_data: dict) -> OrgRoleResponseDTO:
        """Update an org role."""
        pass

    @abstractmethod
    async def delete(self, role_id: int) -> None:
        """Delete an org role."""
        pass

    @abstractmethod
    async def exists_by_name(self, organization_id: int, name: str) -> bool:
        """Check if role name exists in organization."""
        pass
