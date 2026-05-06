from typing import Any, Optional, Protocol, TypeVar, runtime_checkable

from dependency_injector import providers

from app.application.system_settings.use_cases.bulk_update_settings import (
    BulkUpdateSettingsUseCase,
)
from app.application.system_settings.use_cases.export_settings import (
    ExportSettingsUseCase,
)
from app.application.system_settings.use_cases.get_system_setting import (
    GetSystemSettingUseCase,
)
from app.application.system_settings.use_cases.list_system_settings import (
    ListSystemSettingsUseCase,
)
from app.application.system_settings.use_cases.update_system_setting import (
    UpdateSystemSettingUseCase,
)
from app.bootstrap.base_container import BaseContainer
from app.infrastructure.system_settings.repository_impl import (
    SystemSettingRepositoryImpl,
)

# Type aliases for better type checking and readability
T = TypeVar("T")


@runtime_checkable
class SystemSettingsRepository(Protocol):
    """Protocol for System Settings repository operations."""

    async def create(self, user: Any) -> Any:
        ...

    async def get_by_id(self, user_id: str) -> Optional[Any]:
        ...

    async def update(self, user: Any) -> Any:
        ...


@runtime_checkable
class SystemSettingsService(Protocol):
    """Protocol for System Settings service operations."""

    async def get_settings(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def update_settings(self, *args: Any, **kwargs: Any) -> Any:
        ...


class SystemSettingsContainer(BaseContainer):
    """System Settings feature container — inherits infrastructure from BaseContainer.

    This container provides all dependencies for system settings,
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
    system_settings_repository = providers.Factory(
        SystemSettingRepositoryImpl,
        unit_of_work=BaseContainer.unit_of_work,
    )
    """System Settings repository.

    Handles database operations for system settings.
    """

    # ========================================================================
    # Use Cases
    # ========================================================================
    get_system_setting = providers.Factory(
        GetSystemSettingUseCase,
        repository=system_settings_repository,
        logger=BaseContainer.logger,
    )

    list_system_settings = providers.Factory(
        ListSystemSettingsUseCase,
        repository=system_settings_repository,
        logger=BaseContainer.logger,
    )

    update_system_setting = providers.Factory(
        UpdateSystemSettingUseCase,
        repository=system_settings_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )

    bulk_update_settings = providers.Factory(
        BulkUpdateSettingsUseCase,
        repository=system_settings_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )

    export_settings = providers.Factory(
        ExportSettingsUseCase,
        repository=system_settings_repository,
        logger=BaseContainer.logger,
    )
