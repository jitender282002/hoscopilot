from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any

from app.domain.dashboard_cache.entities import DashboardCache


class DashboardCacheReader(ABC):
    """Interface for reading dashboard cache data."""

    @abstractmethod
    async def get_by_id(self, cache_id: int) -> Optional[DashboardCache]:
        """Get dashboard cache entry by ID."""
        ...

    @abstractmethod
    async def get_by_key(self, widget_key: str, organization_id: int) -> Optional[DashboardCache]:
        """Get dashboard cache entry by widget key and organization."""
        ...

    @abstractmethod
    async def list_by_organization(
        self, organization_id: int, skip: int = 0, limit: int = 100
    ) -> List[DashboardCache]:
        """List dashboard cache entries by organization."""
        ...

    @abstractmethod
    async def list_stale(self, max_age_minutes: int = 60, skip: int = 0, limit: int = 100) -> List[DashboardCache]:
        """List stale dashboard cache entries."""
        ...

    @abstractmethod
    async def list_fresh(self, organization_id: Optional[int] = None, max_age_minutes: int = 60, skip: int = 0,
                         limit: int = 100) -> List[DashboardCache]:
        """List fresh (non-stale) dashboard cache entries."""
        ...


class DashboardCacheWriter(ABC):
    """Interface for writing dashboard cache data."""

    @abstractmethod
    async def create(self, cache: DashboardCache) -> DashboardCache:
        """Create a new dashboard cache entry."""
        ...

    @abstractmethod
    async def update(self, cache: DashboardCache) -> DashboardCache:
        """Update an existing dashboard cache entry."""
        ...


class DashboardCacheRepository(DashboardCacheReader, DashboardCacheWriter):
    """Combined dashboard cache repository interface."""

    @abstractmethod
    async def delete(self, cache_id: int) -> bool:
        """Delete a dashboard cache entry."""
        ...

    @abstractmethod
    async def delete_by_key(self, widget_key: str, organization_id: int) -> bool:
        """Delete dashboard cache entry by widget key and organization."""
        ...

    @abstractmethod
    async def delete_stale(self, max_age_minutes: int = 60) -> int:
        """Delete all stale cache entries and return count of deleted entries."""
        ...

    @abstractmethod
    async def cleanup_by_organization(self, organization_id: int) -> int:
        """Clean up all cache entries for an organization and return count."""
        ...

    @abstractmethod
    async def count_by_organization(self, organization_id: int) -> int:
        """Count dashboard cache entries for an organization."""
        ...

    @abstractmethod
    async def count_stale(self, max_age_minutes: int = 60) -> int:
        """Count stale dashboard cache entries."""
        ...

    @abstractmethod
    async def get_cache_stats(self, organization_id: Optional[int] = None, max_age_minutes: int = 60) -> Dict[str, Any]:
        """Get cache statistics including total entries, stale entries, etc."""
        ...
