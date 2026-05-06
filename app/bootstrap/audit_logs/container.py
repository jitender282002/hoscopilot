"""Audit Logs module container.

This container provides all dependencies related to audit logging,
including repositories, services, and use cases following Clean Architecture and DDD principles.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Protocol, TypeVar, runtime_checkable

from dependency_injector import providers

from app.bootstrap.base_container import BaseContainer
from app.domain.audit.logs.entities import AuditLog
from app.infrastructure.audit.logs.repository_impl import AuditLogsRepositoryImpl

# Type aliases for better type checking and readability
T = TypeVar("T")


@runtime_checkable
class AuditLogger(Protocol):
    """Protocol defining the audit logger interface."""

    async def log_event(
        self,
        event_type: str,
        actor_admin_id: Optional[int] = None,
        actor_org_user_id: Optional[int] = None,
        details: Dict[str, Any] = None,
    ) -> None:
        ...


@runtime_checkable
class AuditLogsRepository(Protocol):
    """Protocol for Audit Logs repository operations."""

    async def create(self, log: AuditLog) -> AuditLog:
        ...

    async def get_by_id(self, log_id: int) -> Optional[AuditLog]:
        ...

    async def find_by_actor(
        self,
        actor_admin_id: Optional[int] = None,
        actor_org_user_id: Optional[int] = None,
    ) -> List[AuditLog]:
        ...

    async def find_by_action(self, action: str) -> List[AuditLog]:
        ...

    async def list_all(self, skip: int = 0, limit: int = 100) -> List[AuditLog]:
        ...

    async def update(self, log: AuditLog) -> AuditLog:
        ...

    async def delete(self, log_id: int) -> bool:
        ...


class AuditLogsContainer(BaseContainer):
    """Audit Logs feature container — inherits infrastructure from BaseContainer.

    This container provides all dependencies for audit logging,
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
    - AUDIT_LOG_RETENTION_DAYS: Number of days to retain audit logs
    - AUDIT_LOG_LEVEL: Minimum log level for audit events
    - AUDIT_LOG_ENABLED: Whether audit logging is enabled
    - AUDIT_LOG_SENSITIVE_FIELDS: List of field names to redact
    """

    # ========================================================================
    # Repositories
    # ========================================================================
    audit_logs_repository = providers.Singleton(
        AuditLogsRepositoryImpl,
        session_factory=BaseContainer.session_factory,
    )
    """Audit logs repository.
    
    Handles all database operations for audit logs including:
    - Creating new audit log entries
    - Querying and filtering logs
    - Archiving and purging old logs
    
    Uses session_factory directly (like SecurityLogsRepository) for independent
    transaction management to ensure audit logs are persisted immediately.
    """

    # ========================================================================
    # Use Cases
    # ========================================================================
    # Log Management
    create_audit_log = providers.Factory(
        "app.application.audit.logs.use_cases.create_audit_log.CreateAuditLogUseCase",
        audit_log_repository=audit_logs_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        tracer=BaseContainer.tracer,
    )
    """Create a new audit log entry.
    
    Dependencies:
    - repository: Audit logs repository
    - unit_of_work: Database transaction management
    - logger: Application logger
    """

    get_audit_log_by_id = providers.Factory(
        "app.application.audit.logs.use_cases.get_audit_log.GetAuditLogByIdUseCase",
        repository=audit_logs_repository,
    )
    """Retrieve an audit log entry by its ID.
    
    Dependencies:
    - repository: Audit logs repository
    """

    search_audit_logs = providers.Factory(
        "app.application.audit.logs.use_cases.search_audit_logs.SearchAuditLogsUseCase",
        repository=audit_logs_repository,
    )
    """Search audit logs with various filtering criteria.
    
    Dependencies:
    - repository: Audit logs repository
    """

    # Archive and Maintenance
    archive_old_logs = providers.Factory(
        "app.application.audit.logs.use_cases.archive_logs.ArchiveOldAuditLogsUseCase",
        repository=audit_logs_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
    )
    """Archive audit logs older than the configured retention period.
    
    Dependencies:
    - repository: Audit logs repository
    - unit_of_work: Database transaction management
    - logger: Application logger
    """

    purge_archived_logs = providers.Factory(
        "app.application.audit.logs.use_cases.purge_logs.PurgeArchivedAuditLogsUseCase",
        repository=audit_logs_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
    )
    """Permanently delete archived audit logs.
    
    Dependencies:
    - repository: Audit logs repository
    - unit_of_work: Database transaction management
    - logger: Application logger
    """

    # Reporting
    generate_audit_report = providers.Factory(
        "app.application.audit.logs.use_cases.generate_report.GenerateAuditReportUseCase",
        repository=audit_logs_repository,
        logger=BaseContainer.logger,
    )
    """Generate an audit report for a specific time period.
    
    Dependencies:
    - repository: Audit logs repository
    - logger: Application logger
    """

    # Security
    redact_sensitive_data = providers.Factory(
        "app.application.audit.logs.use_cases.redact_data.RedactSensitiveDataUseCase",
        settings=settings,
    )
    """Redact sensitive data from audit log entries.
    
    Dependencies:
    - settings: Application settings (for sensitive field configuration)
    """

    # Integration
    export_audit_logs = providers.Factory(
        "app.application.audit.logs.use_cases.export_logs.ExportAuditLogsUseCase",
        repository=audit_logs_repository,
        logger=BaseContainer.logger,
    )
    """Export audit logs in various formats.
    
    Dependencies:
    - repository: Audit logs repository
    - logger: Application logger
    """

    # System Operations
    get_audit_log_statistics = providers.Factory(
        "app.application.audit.logs.use_cases.statistics.GetAuditLogStatisticsUseCase",
        repository=audit_logs_repository,
    )
    """Get statistics about audit logs.
    
    Dependencies:
    - repository: Audit logs repository
    """

    # ========================================================================
    # Service Layer
    # ========================================================================
    audit_log_service = providers.Factory(
        "app.application.audit.logs.services.AuditLogService",
        create_audit_log=create_audit_log,
        get_audit_log_by_id=get_audit_log_by_id,
        search_audit_logs=search_audit_logs,
        redact_sensitive_data=redact_sensitive_data,
        logger=BaseContainer.logger,
    )
    """Audit log service providing a unified interface for audit logging operations."""

    # ========================================================================
    # Compatibility Aliases
    # ========================================================================
    # For backward compatibility
    log_event = create_audit_log
    get_log = get_audit_log_by_id
    find_logs = search_audit_logs
    # Use Cases (wire as implemented)
    # ========================================================================
    # Example use case (uncomment and implement as needed):
    # log_audit_event = providers.Factory(
    #     LogAuditEvent,
    #     repository=audit_logs_repository,
    #     logger=BaseContainer.logger,
    # )
