"""Dashboard Cache module container.

This container provides all dependencies related to dashboard caching,
including repositories, services, and use cases following Clean Architecture
and Domain-Driven Design principles.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Protocol, TypeVar, runtime_checkable

from dependency_injector import providers

from app.bootstrap.base_container import BaseContainer
from app.domain.dashboard_cache.entities import DashboardCache

# Type aliases for better type checking and readability
T = TypeVar("T")


@runtime_checkable
class AuditLogger(Protocol):
    """Protocol defining the audit logger interface."""

    async def log_event(
        self, event_type: str, user_id: str, details: Dict[str, Any]
    ) -> None:
        ...


@runtime_checkable
class DashboardCacheRepository(Protocol):
    """Protocol for Dashboard Cache repository operations."""

    async def create(self, cache: DashboardCache) -> DashboardCache:
        ...

    async def get_by_id(self, cache_id: str) -> Optional[DashboardCache]:
        ...

    async def get_by_key(self, key: str) -> Optional[DashboardCache]:
        ...

    async def update(self, cache: DashboardCache) -> None:
        ...

    async def delete(self, cache_id: str) -> None:
        ...

    async def invalidate_by_pattern(self, pattern: str) -> int:
        ...

    async def list_caches(self, filters: Dict[str, Any]) -> List[DashboardCache]:
        ...

    async def cleanup_expired(self) -> int:
        ...


@runtime_checkable
class DashboardCacheService(Protocol):
    """Protocol for Dashboard Cache service operations."""

    async def create_cache(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def get_cache(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def update_cache(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def delete_cache(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def invalidate_by_pattern(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def list_caches(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def cleanup_expired(self, *args: Any, **kwargs: Any) -> Any:
        ...


class DashboardCacheContainer(BaseContainer):
    """Dashboard Cache feature container — inherits infrastructure from BaseContainer.

    This container provides all dependencies for dashboard caching,
    including repositories, services, and use cases, following Clean Architecture
    and Domain-Driven Design principles.

    Dependencies are organized by their role in the application architecture:
    - Repositories: Data access layer
    - Services: Domain services
    - Use Cases: Application-specific operations
    """

    # ========================================================================
    # Module-Specific Dependencies (not in BaseContainer)
    # ========================================================================
    settings = providers.Dependency()
    """Application settings provider.
    
    Expected to provide:
    - DASHBOARD_CACHE_TTL: Default time-to-live for cache entries
    - DASHBOARD_CACHE_MAX_SIZE: Maximum size of cache entries
    - DASHBOARD_CACHE_CLEANUP_INTERVAL: Interval for cleanup operations
    - DASHBOARD_CACHE_BATCH_SIZE: Batch size for bulk operations
    """

    # audit_logger = BaseContainer.audit_logger
    """Audit logging service for security-relevant events.
    
    Implements the AuditLogger protocol with the following method:
    - log_event(event_type: str, user_id: str, details: dict[str, Any]) -> None
    """

    # ========================================================================
    # Repositories
    # ========================================================================
    dashboard_cache_repository = providers.Dependency(
        instance_of=DashboardCacheRepository
    )
    """Dashboard Cache repository.
    
    Handles:
    - CRUD operations for dashboard cache entries
    - Cache invalidation and cleanup
    - Pattern-based cache operations
    """

    # ========================================================================
    # Use Cases
    # ========================================================================
    # Cache Management
    create_dashboard_cache = providers.Factory(
        "app.application.dashboard_cache.use_cases.create_cache.CreateDashboardCacheUseCase",
        dashboard_cache_repository=dashboard_cache_repository,
        unit_of_work=BaseContainer.unit_of_work,
        settings=settings,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Create a new dashboard cache entry.
    
    Dependencies:
    - dashboard_cache_repository: For cache storage
    - unit_of_work: For transaction management
    - settings: For TTL configuration
    - logger: For application logging
    - audit_logger: For security auditing
    """

    get_dashboard_cache = providers.Factory(
        "app.application.dashboard_cache.use_cases.get_cache.GetDashboardCacheUseCase",
        dashboard_cache_repository=dashboard_cache_repository,
        logger=BaseContainer.logger,
    )
    """Retrieve a dashboard cache entry by ID or key.
    
    Dependencies:
    - dashboard_cache_repository: For cache retrieval
    - logger: For application logging
    """

    update_dashboard_cache = providers.Factory(
        "app.application.dashboard_cache.use_cases.update_cache.UpdateDashboardCacheUseCase",
        dashboard_cache_repository=dashboard_cache_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Update a dashboard cache entry.
    
    Dependencies:
    - dashboard_cache_repository: For cache updates
    - unit_of_work: For transaction management
    - logger: For application logging
    - audit_logger: For security auditing
    """

    delete_dashboard_cache = providers.Factory(
        "app.application.dashboard_cache.use_cases.delete_cache.DeleteDashboardCacheUseCase",
        dashboard_cache_repository=dashboard_cache_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Delete a dashboard cache entry.
    
    Dependencies:
    - dashboard_cache_repository: For cache deletion
    - unit_of_work: For transaction management
    - logger: For application logging
    - audit_logger: For security auditing
    """

    # Cache Operations
    invalidate_dashboard_cache_by_pattern = providers.Factory(
        "app.application.dashboard_cache.use_cases.invalidate_cache.InvalidateDashboardCacheByPatternUseCase",
        dashboard_cache_repository=dashboard_cache_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Invalidate dashboard cache entries by pattern.
    
    Dependencies:
    - dashboard_cache_repository: For cache invalidation
    - unit_of_work: For transaction management
    - logger: For application logging
    - audit_logger: For security auditing
    """

    list_dashboard_caches = providers.Factory(
        "app.application.dashboard_cache.use_cases.list_caches.ListDashboardCachesUseCase",
        dashboard_cache_repository=dashboard_cache_repository,
        logger=BaseContainer.logger,
    )
    """List dashboard cache entries with filtering.
    
    Dependencies:
    - dashboard_cache_repository: For cache listing
    - logger: For application logging
    """

    # Maintenance
    cleanup_expired_dashboard_cache = providers.Factory(
        "app.application.dashboard_cache.use_cases.cleanup.CleanupExpiredDashboardCacheUseCase",
        dashboard_cache_repository=dashboard_cache_repository,
        settings=settings,
        logger=BaseContainer.logger,
    )
    """Clean up expired dashboard cache entries.
    
    Dependencies:
    - dashboard_cache_repository: For cache cleanup
    - settings: For cleanup configuration
    - logger: For application logging
    """

    # ========================================================================
    # Service Layer
    # ========================================================================
    dashboard_cache_service = providers.Factory(
        "app.application.dashboard_cache.services.DashboardCacheService",
        create_cache=create_dashboard_cache,
        get_cache=get_dashboard_cache,
        update_cache=update_dashboard_cache,
        delete_cache=delete_dashboard_cache,
        invalidate_by_pattern=invalidate_dashboard_cache_by_pattern,
        list_caches=list_dashboard_caches,
        cleanup_expired=cleanup_expired_dashboard_cache,
        logger=BaseContainer.logger,
    )
    """Dashboard Cache service providing a unified interface for cache operations."""

    # ========================================================================
    # Compatibility Aliases
    # ========================================================================
    # For backward compatibility
    repository = dashboard_cache_repository
    service = dashboard_cache_service
