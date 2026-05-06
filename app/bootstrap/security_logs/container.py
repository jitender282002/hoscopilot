from typing import Any, List, Optional, Protocol, TypeVar, runtime_checkable

from dependency_injector import providers

from app.bootstrap.base_container import BaseContainer
from app.infrastructure.security_logs.repository_impl import SecurityLogsRepositoryImpl

# Type aliases for better type checking and readability
T = TypeVar("T")


@runtime_checkable
class SecurityLogsRepository(Protocol):
    """Protocol for Security Logs repository operations."""

    async def create(self, log: Any) -> Any:
        ...

    async def get_by_id(self, log_id: str) -> Optional[Any]:
        ...  # UUID string

    async def find_by_user(
        self, org_user_id: Optional[int] = None, admin_id: Optional[int] = None
    ) -> List[Any]:
        ...

    async def find_by_event_type(self, event_type: str) -> List[Any]:
        ...

    async def list_all(self, skip: int = 0, limit: int = 100) -> List[Any]:
        ...

    async def update(self, log: Any) -> Any:
        ...

    async def delete(self, log_id: str) -> bool:
        ...

    async def list_logs(self, *args: Any, **kwargs: Any) -> Any:
        ...


@runtime_checkable
class SecurityLogsService(Protocol):
    """Protocol for Security Logs service operations."""

    async def log_security_event(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def get_log(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def list_logs(self, *args: Any, **kwargs: Any) -> Any:
        ...


class SecurityLogsContainer(BaseContainer):
    """Security Logs feature container — inherits infrastructure from BaseContainer.

    This container provides all dependencies for security logs,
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
    security_logs_repository = providers.Factory(
        SecurityLogsRepositoryImpl,
        unit_of_work=BaseContainer.unit_of_work,
    )
    """Security Logs repository.
    
    Handles database operations for security logs.
    """

    # ========================================================================
    # Service Layer
    # ========================================================================
    # Add service layer definitions here when implemented
