"""Permissions Catalog Repository Interface."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from app.domain.permissions_catalog.entities import Permission


class PermissionsCatalogRepositoryInterface(ABC):
    """Repository interface for permissions catalog."""

    @abstractmethod
    async def create(self, permission: Permission) -> Permission:
        """Create a new permission."""
        pass

    @abstractmethod
    async def get_by_id(self, permission_id: str) -> Optional[Permission]:
        """Get permission by ID."""
        pass

    @abstractmethod
    async def find_by_resource(self, resource: str) -> List[Permission]:
        """Find permissions by resource."""
        pass

    @abstractmethod
    async def find_by_action(self, action: str) -> List[Permission]:
        """Find permissions by action."""
        pass

    @abstractmethod
    async def list_all(self, skip: int = 0, limit: int = 100) -> List[Permission]:
        """List all permissions with pagination."""
        pass

    @abstractmethod
    async def update(self, permission: Permission) -> Permission:
        """Update an existing permission."""
        pass

    @abstractmethod
    async def delete(self, permission_id: str) -> bool:
        """Delete a permission."""
        pass
