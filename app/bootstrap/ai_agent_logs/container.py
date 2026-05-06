"""AI Agent Logs module container.

This container provides all dependencies related to AI agent logging,
including repositories, services, and use cases following Clean Architecture
and Domain-Driven Design principles.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Protocol, TypeVar, runtime_checkable

from dependency_injector import providers

from app.bootstrap.base_container import BaseContainer
from app.domain.ai_agent_logs.entities import AIAgentLog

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
class AIAgentLogsRepository(Protocol):
    """Protocol for AI Agent Logs repository operations."""

    async def create(self, log: AIAgentLog) -> AIAgentLog:
        ...

    async def get_by_id(self, log_id: str) -> Optional[AIAgentLog]:
        ...

    async def list_logs(
        self,
        *,
        agent_id: Optional[str] = None,
        user_id: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[AIAgentLog]:
        ...

    async def delete_old_logs(self, days: int) -> int:
        ...


@runtime_checkable
class AIAgentLogsService(Protocol):
    """Protocol for AI Agent Logs service operations."""

    async def create_log(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def get_log(self, log_id: str) -> Optional[AIAgentLog]:
        ...

    async def list_logs(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def cleanup_old_logs(self, *args: Any, **kwargs: Any) -> Any:
        ...


class AIAgentLogsContainer(BaseContainer):
    """AI Agent Logs feature container — inherits infrastructure from BaseContainer.

    This container provides all dependencies for AI agent logging,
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
    - AI_LOGS_RETENTION_DAYS: Number of days to retain logs
    - AI_LOGS_PAGE_SIZE: Default number of logs per page
    - AI_LOGS_MAX_PAGE_SIZE: Maximum number of logs per page
    - AI_LOGS_CLEANUP_BATCH_SIZE: Batch size for log cleanup
    """

    # audit_logger = BaseContainer.audit_logger
    """Audit logging service for security-relevant events.
    
    Implements the AuditLogger protocol with the following method:
    - log_event(event_type: str, user_id: str, details: dict[str, Any]) -> None
    """

    # ========================================================================
    # Repositories
    # ========================================================================
    ai_agent_logs_repository = providers.Dependency(instance_of=AIAgentLogsRepository)
    """AI Agent Logs repository.
    
    Handles:
    - CRUD operations for AI agent logs
    - Log retrieval with filtering and pagination
    - Log cleanup and retention
    """

    # ========================================================================
    # Use Cases
    # ========================================================================
    # Log Management
    create_ai_agent_log = providers.Factory(
        "app.application.ai_agent_logs.use_cases.create_log.CreateAIAgentLogUseCase",
        ai_agent_logs_repository=ai_agent_logs_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Create a new AI agent log entry.
    
    Dependencies:
    - ai_agent_logs_repository: For log storage
    - unit_of_work: For transaction management
    - logger: For application logging
    - audit_logger: For security auditing
    """

    get_ai_agent_log = providers.Factory(
        "app.application.ai_agent_logs.use_cases.get_log.GetAIAgentLogUseCase",
        ai_agent_logs_repository=ai_agent_logs_repository,
        logger=BaseContainer.logger,
    )
    """Retrieve an AI agent log by ID.
    
    Dependencies:
    - ai_agent_logs_repository: For log retrieval
    - logger: For application logging
    """

    list_ai_agent_logs = providers.Factory(
        "app.application.ai_agent_logs.use_cases.list_logs.ListAIAgentLogsUseCase",
        ai_agent_logs_repository=ai_agent_logs_repository,
        settings=settings,
        logger=BaseContainer.logger,
    )
    """List AI agent logs with filtering and pagination.
    
    Dependencies:
    - ai_agent_logs_repository: For log retrieval
    - settings: For pagination configuration
    - logger: For application logging
    """

    # Maintenance
    cleanup_old_ai_agent_logs = providers.Factory(
        "app.application.ai_agent_logs.use_cases.cleanup.CleanupOldAIAgentLogsUseCase",
        ai_agent_logs_repository=ai_agent_logs_repository,
        settings=settings,
        logger=BaseContainer.logger,
    )
    """Clean up old AI agent logs based on retention policy.
    
    Dependencies:
    - ai_agent_logs_repository: For log deletion
    - settings: For retention configuration
    - logger: For application logging
    """

    # ========================================================================
    # Service Layer
    # ========================================================================
    ai_agent_logs_service = providers.Factory(
        "app.application.ai_agent_logs.services.AIAgentLogsService",
        create_log=create_ai_agent_log,
        get_log=get_ai_agent_log,
        list_logs=list_ai_agent_logs,
        cleanup_old_logs=cleanup_old_ai_agent_logs,
        logger=BaseContainer.logger,
    )
    """AI Agent Logs service providing a unified interface for log operations."""

    # ========================================================================
    # Compatibility Aliases
    # ========================================================================
    # For backward compatibility
    repository = ai_agent_logs_repository
    service = ai_agent_logs_service
