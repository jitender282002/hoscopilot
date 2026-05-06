"""Dependency injection providers for AI Agent Logs endpoints.

This module contains FastAPI dependency providers that wire up the application's
dependency injection container to the API endpoints.
"""
import logging
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from dependency_injector.wiring import inject, Provide
from fastapi import Depends, HTTPException, status
from opentelemetry import trace
from pydantic import BaseModel, Field, field_validator

from app.bootstrap.application import ApplicationContainer
from app.core.auth import require_authenticated
from app.domain.admin_users.entities import AdminUser as User

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)

# Track usage of dependencies
_dependency_usage = {}

def _track_dependency_usage(dependency_name: str) -> None:
    """Track usage of a dependency for monitoring and debugging."""
    _dependency_usage[dependency_name] = _dependency_usage.get(dependency_name, 0) + 1
    logger.debug(f"Dependency used: {dependency_name} (total: {_dependency_usage[dependency_name]})")

def get_dependency_usage() -> dict:
    """Get usage statistics for all dependencies."""
    return dict(_dependency_usage)

from app.core.middleware.request_context import request_context_var

def _provide_use_case(use_case_name: str) -> Callable:
    """Create a dependency provider for a specific use case with tracing and monitoring.

    Args:
        use_case_name: The name of the use case to provide.

    Returns:
        A dependency provider function that can be used with FastAPI's Depends().
    """
    @inject
    async def provider(
        container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
    ) -> Any:
        # Track dependency usage
        _track_dependency_usage(use_case_name)

        # Get request ID from context
        request_ctx = request_context_var.get()
        request_id = request_ctx.request_id if request_ctx else "unknown"

        # Create a span for this dependency
        with tracer.start_as_current_span(f"dependency.{use_case_name}") as span:
            span.set_attribute("http.request_id", request_id)
            span.set_attribute("dependency.name", use_case_name)

            try:
                # Get the use case factory from the container
                use_case_factory = getattr(container.ai_agent_logs, use_case_name, None)
                if use_case_factory is None:
                    error_msg = f"No such use case: {use_case_name}"
                    logger.error(error_msg)
                    span.record_exception(ValueError(error_msg))
                    span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
                    raise ValueError(error_msg)

                # Call the factory to create a new instance
                instance = use_case_factory()
                span.set_status(trace.Status(trace.StatusCode.OK))
                return instance

            except Exception as e:
                logger.exception(f"Error providing use case {use_case_name}")
                span.record_exception(e)
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                raise

    # Set the name and docstring for better debugging
    provider.__name__ = f"{use_case_name}_provider"
    provider.__doc__ = f"Dependency provider for {use_case_name} use case."
    return provider

# Pydantic Models for Request/Response Validation
class AgentLogLevel(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    DEBUG = "debug"

class AgentLogCreateDTO(BaseModel):
    agent_id: str = Field(..., min_length=1, max_length=100, description="ID of the agent")
    level: AgentLogLevel = Field(..., description="Log level")
    message: str = Field(..., min_length=1, description="Log message")
    context: Dict[str, Any] = Field(default_factory=dict, description="Additional context data")
    timestamp: Optional[datetime] = Field(default_factory=datetime.utcnow, description="Log timestamp")

class AgentLogFilterDTO(BaseModel):
    start_time: Optional[datetime] = Field(None, description="Filter logs after this timestamp")
    end_time: Optional[datetime] = Field(None, description="Filter logs before this timestamp")
    level: Optional[AgentLogLevel] = None
    agent_id: Optional[str] = None
    search: Optional[str] = Field(None, description="Search term to filter logs by message or context")

    @field_validator('end_time')
    @classmethod
    def validate_timestamps(cls, v, values):
        if v and 'start_time' in values and values['start_time'] and v < values['start_time']:
            raise ValueError('end_time must be after start_time')
        if v and v > datetime.now(timezone.utc) + timedelta(minutes=5):  # Allow for small clock skew
            raise ValueError('end_time cannot be in the future')
        return v

# Common dependencies
async def get_agent_log(
    log_id: int,
    current_user: User = Depends(require_authenticated),
    get_use_case=Depends(_provide_use_case("get_agent_log_use_case")),
) -> Any:
    """Get agent log by ID with proper error handling and tracing.

    Args:
        log_id: The ID of the log entry to retrieve
        current_user: The authenticated user
        get_use_case: The injected use case for retrieving log entries

    Returns:
        The requested log entry

    Raises:
        HTTPException: If the log entry is not found or access is denied
    """
    # Get request ID from context
    request_ctx = request_context_var.get()
    request_id = request_ctx.request_id if request_ctx else "unknown"

    with tracer.start_as_current_span("get_agent_log_dependency") as span:
        span.set_attributes({
            "log.id": log_id,
            "http.request_id": request_id,
            "user.id": str(current_user.id) if current_user else "anonymous"
        })

        try:
            log_entry = await get_use_case.execute(log_id)
            if not log_entry:
                error_msg = f"Agent log not found with ID: {log_id}"
                logger.warning(error_msg)
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=error_msg
                )

            # TODO: Add authorization check here if needed
            # if not has_permission(current_user, log_entry):
            #     raise HTTPException(
            #         status_code=status.HTTP_403_FORBIDDEN,
            #         detail="Not authorized to access this log entry"
            #     )

            return log_entry

        except HTTPException:
            raise
        except Exception as e:
            error_msg = f"Error retrieving agent log {log_id}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while retrieving the log entry"
            )

async def list_agent_logs(
    filters: AgentLogFilterDTO,
    limit: int = 100,
    offset: int = 0,
    current_user: User = Depends(require_authenticated),
    list_use_case=Depends(_provide_use_case("list_agent_logs_use_case")),
) -> List[Any]:
    """List agent logs with filtering and pagination.

    Args:
        filters: Filter criteria for the logs
        limit: Maximum number of results to return
        offset: Number of results to skip
        current_user: The authenticated user
        list_use_case: The injected use case for listing logs

    Returns:
        A paginated list of log entries
    """
    # Get request ID from context
    request_ctx = request_context_var.get()
    request_id = request_ctx.request_id if request_ctx else "unknown"

    with tracer.start_as_current_span("list_agent_logs_dependency") as span:
        span.set_attributes({
            "http.request_id": request_id,
            "user.id": str(current_user.id) if current_user else "anonymous",
            "filters": filters.dict(exclude_none=True),
            "pagination.limit": limit,
            "pagination.offset": offset
        })

        try:
            return await list_use_case.execute(
                filters=filters.dict(exclude_none=True),
                limit=min(limit, 1000),  # Enforce maximum limit
                offset=offset
            )

        except ValueError as e:
            error_msg = f"Invalid filter parameters: {str(e)}"
            logger.warning(error_msg)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg
            )
        except Exception as e:
            error_msg = f"Error listing agent logs: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while listing agent logs"
            )

async def create_agent_log(
    log_data: AgentLogCreateDTO,
    current_user: User = Depends(require_authenticated),
    create_use_case=Depends(_provide_use_case("create_agent_log_use_case")),
) -> Any:
    """Create a new agent log entry.

    Args:
        log_data: The log entry data
        current_user: The authenticated user
        create_use_case: The injected use case for creating log entries

    Returns:
        The created log entry
    """
    # Get request ID from context
    request_ctx = request_context_var.get()
    request_id = request_ctx.request_id if request_ctx else "unknown"

    with tracer.start_as_current_span("create_agent_log_dependency") as span:
        span.set_attributes({
            "http.request_id": request_id,
            "user.id": str(current_user.id) if current_user else "anonymous",
            "log.agent_id": log_data.agent_id,
            "log.level": log_data.level
        })

        try:
            # Add user context to log data
            log_data_dict = log_data.dict()
            if current_user:
                log_data_dict.setdefault("context", {})["user_id"] = str(current_user.id)

            return await create_use_case.execute(**log_data_dict)

        except ValueError as e:
            error_msg = f"Invalid log data: {str(e)}"
            logger.warning(error_msg)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg
            )
        except Exception as e:
            error_msg = f"Error creating agent log: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while creating the log entry"
            )

# Export common dependencies for easier imports
__all__ = [
    "get_agent_log",
    "list_agent_logs",
    "create_agent_log",
    "AgentLogCreateDTO",
    "AgentLogFilterDTO",
    "AgentLogLevel",
    # Use case providers
    "create_agent_log_use_case",
    "list_agent_logs_use_case",
    "get_agent_log_use_case",
    "update_agent_log_use_case",
    "delete_agent_log_use_case",
    "get_agent_log_stats_use_case",
    "cleanup_agent_logs_use_case",
]

# Create use case dependency providers
create_agent_log_use_case = _provide_use_case("create_agent_log_use_case")
list_agent_logs_use_case = _provide_use_case("list_agent_logs_use_case")
get_agent_log_use_case = _provide_use_case("get_agent_log_use_case")
update_agent_log_use_case = _provide_use_case("update_agent_log_use_case")
delete_agent_log_use_case = _provide_use_case("delete_agent_log_use_case")
get_agent_log_stats_use_case = _provide_use_case("get_agent_log_stats_use_case")
cleanup_agent_logs_use_case = _provide_use_case("cleanup_agent_logs_use_case")
