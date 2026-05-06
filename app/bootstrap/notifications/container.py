from typing import Any, Optional, Protocol, TypeVar, runtime_checkable, List

from dependency_injector import providers

from app.bootstrap.base_container import BaseContainer
from app.infrastructure.notifications.repository_impl import NotificationsRepositoryImpl

# Type aliases for better type checking and readability
T = TypeVar("T")


@runtime_checkable
class NotificationsRepository(Protocol):
    """Protocol for Notifications repository operations."""

    async def create(self, notification: Any) -> Any:
        ...

    async def get_by_id(self, notification_id: str) -> Optional[Any]:
        ...  # UUID string

    async def find_by_user_id(self, user_id: int) -> List[Any]:
        ...  # int user_id

    async def find_unread(self, user_id: int) -> List[Any]:
        ...

    async def update(self, notification: Any) -> Any:
        ...

    async def list_notifications(self, *args: Any, **kwargs: Any) -> Any:
        ...


@runtime_checkable
class NotificationsService(Protocol):
    """Protocol for Notifications service operations."""

    async def send_notification(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def get_notification(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def list_notifications(self, *args: Any, **kwargs: Any) -> Any:
        ...


class NotificationsContainer(BaseContainer):
    """Notifications feature container — inherits infrastructure from BaseContainer.

    This container provides all dependencies for notifications,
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
    notifications_repository = providers.Factory(
        NotificationsRepositoryImpl,
        unit_of_work=BaseContainer.unit_of_work,
    )
    """Notifications repository.
    
    Handles database operations for notifications.
    """

    # ========================================================================
    # Service Layer
    # ========================================================================
    # Add service layer definitions here when implemented
