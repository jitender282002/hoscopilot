from typing import Any, Optional, Protocol, TypeVar, runtime_checkable

from dependency_injector import providers

from app.bootstrap.base_container import BaseContainer
from app.infrastructure.notifications.events.repository_impl import (
    NotificationEventsRepositoryImpl,
)

# Type aliases for better type checking and readability
T = TypeVar("T")


@runtime_checkable
class NotificationEventsRepository(Protocol):
    """Protocol for Notification Events repository operations."""

    async def create(self, event: Any) -> Any:
        ...

    async def get_by_id(self, event_id: str) -> Optional[Any]:
        ...

    async def list_events(self, *args: Any, **kwargs: Any) -> Any:
        ...


@runtime_checkable
class NotificationEventsService(Protocol):
    """Protocol for Notification Events service operations."""

    async def process_event(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def list_events(self, *args: Any, **kwargs: Any) -> Any:
        ...


class NotificationEventsContainer(BaseContainer):
    """Notification Events feature container — inherits infrastructure from BaseContainer.

    This container provides all dependencies for notification events,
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
    notification_events_repository = providers.Factory(
        NotificationEventsRepositoryImpl,
        unit_of_work=BaseContainer.unit_of_work,
    )
    """Notification Events repository.
    
    Handles database operations for notification events.
    """

    # ========================================================================
    # Service Layer
    # ========================================================================
    # Add service layer definitions here when implemented
