from typing import Any, Optional, Protocol, TypeVar, runtime_checkable

from dependency_injector import providers

from app.bootstrap.base_container import BaseContainer
from app.infrastructure.permissions_catalog.repository_impl import (
    PermissionsCatalogRepositoryImpl,
)

# Type aliases for better type checking and readability
T = TypeVar("T")


@runtime_checkable
class PermissionsCatalogRepository(Protocol):
    """Protocol for Permissions Catalog repository operations."""

    async def create(self, permission: Any) -> Any:
        ...

    async def get_by_id(self, permission_id: str) -> Optional[Any]:
        ...

    async def update(self, permission: Any) -> Any:
        ...

    async def delete(self, permission_id: str) -> Any:
        ...

    async def list_permissions(self, *args: Any, **kwargs: Any) -> Any:
        ...


@runtime_checkable
class PermissionsCatalogService(Protocol):
    """Protocol for Permissions Catalog service operations."""

    async def create_permission(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def get_permission(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def update_permission(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def delete_permission(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def list_permissions(self, *args: Any, **kwargs: Any) -> Any:
        ...


class PermissionsCatalogContainer(BaseContainer):
    """Permissions Catalog feature container — inherits infrastructure from BaseContainer.

    This container provides all dependencies for permissions catalog,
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
    """Application settings provider."""

    # ========================================================================
    # Repositories
    # ========================================================================
    permissions_catalog_repository = providers.Factory(
        PermissionsCatalogRepositoryImpl,
        unit_of_work=BaseContainer.unit_of_work,
    )
    """Permissions Catalog repository.
    
    Handles database operations for permissions catalog.
    """

    # ========================================================================
    # Service Layer
    # ========================================================================
    # Add service layer definitions here when implemented
