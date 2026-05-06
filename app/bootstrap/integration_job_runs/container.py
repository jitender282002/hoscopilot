from typing import Any, Optional, Protocol, TypeVar, runtime_checkable

from dependency_injector import providers

from app.bootstrap.base_container import BaseContainer
from app.infrastructure.integration_job_runs.repository_impl import (
    IntegrationJobRunsRepositoryImpl,
)

# Type aliases for better type checking and readability
T = TypeVar("T")


@runtime_checkable
class IntegrationJobRunsRepository(Protocol):
    """Protocol for Integration Job Runs repository operations."""

    async def create(self, job_run: Any) -> Any:
        ...

    async def get_by_id(self, job_run_id: str) -> Optional[Any]:
        ...

    async def update(self, job_run: Any) -> Any:
        ...

    async def list_runs(self, *args: Any, **kwargs: Any) -> Any:
        ...


@runtime_checkable
class IntegrationJobRunsService(Protocol):
    """Protocol for Integration Job Runs service operations."""

    async def create_run(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def get_run(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def update_run(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def list_runs(self, *args: Any, **kwargs: Any) -> Any:
        ...


class IntegrationJobRunsContainer(BaseContainer):
    """Integration Job Runs feature container — inherits infrastructure from BaseContainer.

    This container provides all dependencies for integration job runs,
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
    integration_job_runs_repository = providers.Singleton(
        IntegrationJobRunsRepositoryImpl,
        unit_of_work=BaseContainer.unit_of_work,
    )
    """Integration Job Runs repository.
    
    Handles database operations for integration job runs.
    """

    # ========================================================================
    # Service Layer
    # ========================================================================
    # Add service layer definitions here when implemented
