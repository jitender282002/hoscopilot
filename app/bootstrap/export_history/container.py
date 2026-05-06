"""Export History module container.

This container provides all dependencies related to export history management,
including repositories, services, and use cases following Clean Architecture and DDD principles.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Protocol, TypeVar, runtime_checkable

from dependency_injector import providers

from app.bootstrap.base_container import BaseContainer
from app.domain.export_history.entities import ExportHistory, ExportTask
from app.infrastructure.export_history.repository_impl import (
    ExportHistoryRepositoryImpl,
)

# Type aliases for better type checking and readability
T = TypeVar("T")


@runtime_checkable
class AuditLogger(Protocol):
    """Protocol defining the audit logger interface."""

    async def log_event(
        self,
        event_type: str,
        user_id: str,
        details: Dict[str, Any],
        source: Optional[str] = None,
        target_id: Optional[str] = None,
    ) -> None:
        ...


@runtime_checkable
class ExportHistoryRepository(Protocol):
    """Protocol for Export History repository operations."""

    async def create(self, export: ExportHistory) -> ExportHistory:
        ...

    async def get_by_id(self, export_id: str) -> Optional[ExportHistory]:
        ...

    async def update(self, export: ExportHistory) -> None:
        ...

    async def delete(self, export_id: str) -> None:
        ...

    async def list_exports(self, filters: Dict[str, Any]) -> List[ExportHistory]:
        ...

    async def get_exports_by_user(self, user_id: str) -> List[ExportHistory]:
        ...

    async def cleanup_old_exports(self, days: int) -> int:
        ...


@runtime_checkable
class ExportTaskRepository(Protocol):
    """Protocol for Export Task repository operations."""

    async def create_task(self, task: ExportTask) -> ExportTask:
        ...

    async def get_task_by_id(self, task_id: str) -> Optional[ExportTask]:
        ...

    async def update_task(self, task: ExportTask) -> None:
        ...

    async def get_pending_tasks(self) -> List[ExportTask]:
        ...

    async def get_running_tasks(self) -> List[ExportTask]:
        ...


class ExportHistoryContainer(BaseContainer):
    """Export History feature container — inherits infrastructure from BaseContainer.

    This container provides all dependencies for export history tracking,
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
    - EXPORT_HISTORY_RETENTION_DAYS: Number of days to retain export records
    - EXPORT_HISTORY_PAGE_SIZE: Default number of exports per page
    - EXPORT_HISTORY_MAX_PAGE_SIZE: Maximum number of exports per page
    - EXPORT_TASK_TIMEOUT: Timeout for export tasks
    """

    # audit_logger = BaseContainer.audit_logger
    """Audit logging service for security-relevant events.
    
    Implements the AuditLogger protocol with the following method:
    - log_event(event_type: str, user_id: str, details: dict[str, Any]) -> None
    """

    # ========================================================================
    # Repositories
    # ========================================================================
    export_history_repository = providers.Singleton(
        ExportHistoryRepositoryImpl,
        unit_of_work=BaseContainer.unit_of_work,
    )
    """Export History repository.
    
    Handles:
    - CRUD operations for export history
    - Export tracking and management
    - Export cleanup and retention
    """

    export_task_repository = providers.Dependency(instance_of=ExportTaskRepository)
    """Export Task repository.
    
    Handles:
    - Task management for exports
    - Task status tracking
    - Background job coordination
    """

    # ========================================================================
    # Use Cases
    # ========================================================================
    create_export_history_use_case = providers.Factory(
        "app.application.export_history.use_cases.create_export_history.CreateExportHistoryUseCase",
        export_history_repo=export_history_repository,
        audit_logger=BaseContainer.audit_logger,
        unit_of_work=BaseContainer.unit_of_work,
    )
    """Create a new export history record.
    
    Dependencies:
    - export_history_repository: For persisting export records
    - audit_logger: For logging export creation events
    """

    get_export_history_use_case = providers.Factory(
        "app.application.export_history.use_cases.get_export_history.GetExportHistoryUseCase",
        export_history_repo=export_history_repository,
    )
    """Retrieve export history records.
    
    Dependencies:
    - export_history_repository: For retrieving export records
    """

    update_export_history_use_case = providers.Factory(
        "app.application.export_history.use_cases.update_export_history.UpdateExportHistoryUseCase",
        export_history_repo=export_history_repository,
        audit_logger=BaseContainer.audit_logger,
        unit_of_work=BaseContainer.unit_of_work,
    )
    """Update an existing export history record.
    
    Dependencies:
    - export_history_repository: For updating export records
    - audit_logger: For logging update events
    """

    delete_export_history_use_case = providers.Factory(
        "app.application.export_history.use_cases.delete_export_history.DeleteExportHistoryUseCase",
        export_history_repo=export_history_repository,
        audit_logger=BaseContainer.audit_logger,
        unit_of_work=BaseContainer.unit_of_work,
    )
    """Delete an export history record.
    
    Dependencies:
    - export_history_repository: For deleting export records
    - audit_logger: For logging deletion events
    """

    list_exports_use_case = providers.Factory(
        "app.application.export_history.use_cases.list_exports.ListExportsUseCase",
        export_history_repo=export_history_repository,
    )
    """List export history records with filtering and pagination.
    
    Dependencies:
    - export_history_repository: For querying export records
    """

    create_export_task_use_case = providers.Factory(
        "app.application.export_history.use_cases.create_export_task.CreateExportTaskUseCase",
        export_task_repo=export_task_repository,
        export_history_repo=export_history_repository,
        audit_logger=BaseContainer.audit_logger,
        unit_of_work=BaseContainer.unit_of_work,
    )
    """Create a new export task.
    
    Dependencies:
    - export_task_repository: For managing export tasks
    - export_history_repository: For updating export status
    - audit_logger: For logging task creation
    """

    process_export_task_use_case = providers.Factory(
        "app.application.export_history.use_cases.process_export_task.ProcessExportTaskUseCase",
        export_task_repo=export_task_repository,
        export_history_repo=export_history_repository,
        settings=settings,
        unit_of_work=BaseContainer.unit_of_work,
    )
    """Process a pending export task.
    
    Dependencies:
    - export_task_repository: For managing export tasks
    - export_history_repository: For updating export status
    - settings: For task timeout configuration
    """

    cleanup_old_exports_use_case = providers.Factory(
        "app.application.export_history.use_cases.cleanup_old_exports.CleanupOldExportsUseCase",
        export_history_repo=export_history_repository,
        settings=settings,
        unit_of_work=BaseContainer.unit_of_work,
    )
    """Clean up old export records based on retention policy.
    
    Dependencies:
    - export_history_repository: For deleting old records
    - settings: For retention period configuration
    """

    # ========================================================================
    # Service Layer
    # ========================================================================
    export_service = providers.Singleton(
        "app.application.export_history.services.export_service.ExportService",
        create_export_history=create_export_history_use_case,
        get_export_history=get_export_history_use_case,
        update_export_history=update_export_history_use_case,
        delete_export_history=delete_export_history_use_case,
        list_exports=list_exports_use_case,
        create_export_task=create_export_task_use_case,
        process_export_task=process_export_task_use_case,
        cleanup_old_exports=cleanup_old_exports_use_case,
    )
    """Service layer for export history operations.
    
    Aggregates all use cases into a single interface for the API layer.
    Provides a clean boundary between domain logic and presentation.
    """

    # ========================================================================
    # Backward Compatibility Aliases
    # ========================================================================
    # For backward compatibility with existing code that directly accesses the repository
    export_history_repo = export_history_repository
    export_task_repo = export_task_repository
