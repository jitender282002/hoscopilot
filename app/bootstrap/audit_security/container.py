"""Audit Security module container.

This container provides all dependencies related to security auditing,
including repositories, services, and use cases following Clean Architecture
and Domain-Driven Design principles.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Protocol, TypeVar, runtime_checkable

from dependency_injector import providers

from app.bootstrap.base_container import BaseContainer
from app.domain.audit.security.entities import AuditSecurityEvent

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
class AuditSecurityRepository(Protocol):
    """Protocol for Audit Security repository operations."""

    async def create(self, audit_log: AuditSecurityEvent) -> AuditSecurityEvent:
        ...

    async def get_by_id(self, log_id: str) -> Optional[AuditSecurityEvent]:
        ...

    async def list_logs(
        self,
        *,
        event_type: Optional[str] = None,
        user_id: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[AuditSecurityEvent]:
        ...

    async def delete_old_logs(self, days: int) -> int:
        ...

    async def get_security_events(
        self, severity: Optional[str] = None
    ) -> List[AuditSecurityEvent]:
        ...


@runtime_checkable
class AuditSecurityService(Protocol):
    """Protocol for Audit Security service operations."""

    async def create_log(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def get_log(self, log_id: str) -> Optional[AuditSecurityEvent]:
        ...

    async def list_logs(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def track_event(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def get_events(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def cleanup_old_logs(self, *args: Any, **kwargs: Any) -> Any:
        ...


class AuditSecurityContainer(BaseContainer):
    """Audit Security feature container — inherits infrastructure from BaseContainer.

    This container provides all dependencies for security auditing,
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
    - AUDIT_SECURITY_RETENTION_DAYS: Number of days to retain security logs
    - AUDIT_SECURITY_PAGE_SIZE: Default number of logs per page
    - AUDIT_SECURITY_MAX_PAGE_SIZE: Maximum number of logs per page
    - AUDIT_SECURITY_CLEANUP_BATCH_SIZE: Batch size for log cleanup
    - SECURITY_EVENT_SEVERITY_LEVELS: Valid severity levels for security events
    """

    # audit_logger = BaseContainer.audit_logger
    """Audit logging service for security-relevant events.
    
    Implements the AuditLogger protocol with the following method:
    - log_event(event_type: str, user_id: str, details: dict[str, Any]) -> None
    """

    # ========================================================================
    # Repositories
    # ========================================================================
    audit_security_repository = providers.Dependency(
        instance_of=AuditSecurityRepository
    )
    """Audit Security repository.
    
    Handles:
    - CRUD operations for security audit logs
    - Log retrieval with filtering and pagination
    - Log cleanup and retention
    - Security event tracking
    """

    # ========================================================================
    # Use Cases
    # ========================================================================
    # Audit Log Management
    create_security_audit_log = providers.Factory(
        "app.application.audit.security.use_cases.create_log.CreateSecurityAuditLogUseCase",
        audit_security_repository=audit_security_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Create a new security audit log entry.
    
    Dependencies:
    - audit_security_repository: For log storage
    - unit_of_work: For transaction management
    - logger: For application logging
    - audit_logger: For security auditing
    """

    get_security_audit_log = providers.Factory(
        "app.application.audit.security.use_cases.get_log.GetSecurityAuditLogUseCase",
        audit_security_repository=audit_security_repository,
        logger=BaseContainer.logger,
    )
    """Retrieve a security audit log by ID.
    
    Dependencies:
    - audit_security_repository: For log retrieval
    - logger: For application logging
    """

    list_security_audit_logs = providers.Factory(
        "app.application.audit.security.use_cases.list_logs.ListSecurityAuditLogsUseCase",
        audit_security_repository=audit_security_repository,
        settings=settings,
        logger=BaseContainer.logger,
    )
    """List security audit logs with filtering and pagination.
    
    Dependencies:
    - audit_security_repository: For log retrieval
    - settings: For pagination configuration
    - logger: For application logging
    """

    # Security Event Management
    track_security_event = providers.Factory(
        "app.application.audit.security.use_cases.track_event.TrackSecurityEventUseCase",
        audit_security_repository=audit_security_repository,
        unit_of_work=BaseContainer.unit_of_work,
        settings=settings,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Track a security event.
    
    Dependencies:
    - audit_security_repository: For event storage
    - unit_of_work: For transaction management
    - settings: For severity validation
    - logger: For application logging
    - audit_logger: For security auditing
    """

    get_security_events = providers.Factory(
        "app.application.audit.security.use_cases.get_events.GetSecurityEventsUseCase",
        audit_security_repository=audit_security_repository,
        settings=settings,
        logger=BaseContainer.logger,
    )
    """Get security events by severity.
    
    Dependencies:
    - audit_security_repository: For event retrieval
    - settings: For severity validation
    - logger: For application logging
    """

    # Maintenance
    cleanup_old_security_audit_logs = providers.Factory(
        "app.application.audit.security.use_cases.cleanup.CleanupOldSecurityAuditLogsUseCase",
        audit_security_repository=audit_security_repository,
        settings=settings,
        logger=BaseContainer.logger,
    )
    """Clean up old security audit logs based on retention policy.
    
    Dependencies:
    - audit_security_repository: For log deletion
    - settings: For retention configuration
    - logger: For application logging
    """

    # ========================================================================
    # Service Layer
    # ========================================================================
    audit_security_service = providers.Factory(
        "app.application.audit.security.services.AuditSecurityService",
        create_log=create_security_audit_log,
        get_log=get_security_audit_log,
        list_logs=list_security_audit_logs,
        track_event=track_security_event,
        get_events=get_security_events,
        cleanup_old_logs=cleanup_old_security_audit_logs,
        logger=BaseContainer.logger,
    )
    """Audit Security service providing a unified interface for security audit operations."""

    # ========================================================================
    # Compatibility Aliases
    # ========================================================================
    # For backward compatibility
    repository = audit_security_repository
    service = audit_security_service
