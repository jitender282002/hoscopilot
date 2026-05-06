from typing import Any, Optional, Protocol, TypeVar, runtime_checkable

from dependency_injector import providers

from app.bootstrap.base_container import BaseContainer
from app.infrastructure.notification_rules.repository_impl import (
    NotificationRuleRepositoryImpl,
)

# Type aliases for better type checking and readability
T = TypeVar("T")


@runtime_checkable
class NotificationRulesRepository(Protocol):
    """Protocol for Notification Rules repository operations."""

    async def create(self, rule: Any) -> Any:
        ...

    async def get_by_id(self, rule_id: str) -> Optional[Any]:
        ...

    async def update(self, rule: Any) -> Any:
        ...

    async def delete(self, rule_id: str) -> Any:
        ...

    async def list_rules(self, *args: Any, **kwargs: Any) -> Any:
        ...


@runtime_checkable
class NotificationRulesService(Protocol):
    """Protocol for Notification Rules service operations."""

    async def create_rule(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def get_rule(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def update_rule(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def delete_rule(self, *args: Any, **kwargs: Any) -> Any:
        ...


class NotificationRulesContainer(BaseContainer):
    """Notification Rules feature container — inherits infrastructure from BaseContainer.

    This container provides all dependencies for notification rules,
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
    notification_rules_repository = providers.Factory(
        NotificationRuleRepositoryImpl,
        unit_of_work=BaseContainer.unit_of_work,
    )
    """Notification Rules repository.
    
    Handles database operations for notification rules.
    """

    # ========================================================================
    # Service Layer
    # ========================================================================
    # Add service layer definitions here when implemented

    # ========================================================================
    # Use Cases
    # ========================================================================
    create_notification_rule_use_case = providers.Factory(
        "app.application.notification_rules.use_cases.create_notification_rule.CreateNotificationRuleUseCase",
        repository=notification_rules_repository,
        unit_of_work=BaseContainer.unit_of_work,
    )
    
    update_notification_rule_use_case = providers.Factory(
        "app.application.notification_rules.use_cases.update_notification_rule.UpdateNotificationRuleUseCase",
        repository=notification_rules_repository,
        unit_of_work=BaseContainer.unit_of_work,
    )

    get_notification_rule_use_case = providers.Factory(
        "app.application.notification_rules.use_cases.get_notification_rule.GetNotificationRuleUseCase",
        repository=notification_rules_repository,
    )

    list_notification_rules_use_case = providers.Factory(
        "app.application.notification_rules.use_cases.list_notification_rules.ListNotificationRulesUseCase",
        repository=notification_rules_repository,
    )

    delete_notification_rule_use_case = providers.Factory(
        "app.application.notification_rules.use_cases.delete_notification_rule.DeleteNotificationRuleUseCase",
        repository=notification_rules_repository,
        unit_of_work=BaseContainer.unit_of_work,
    )
