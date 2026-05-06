"""Dependency injection providers for Audit Logs endpoints.

This module contains FastAPI dependency providers that wire up the application's
dependency injection container to the API endpoints.
"""
import logging
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
from uuid import UUID

from dependency_injector.wiring import inject, Provide
from fastapi import Depends, HTTPException, status
from opentelemetry import trace
from pydantic import BaseModel, Field, field_validator, ConfigDict, ValidationInfo

from app.bootstrap.application import ApplicationContainer
from app.core.auth import require_authenticated, require_admin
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


def _provide_use_case(use_case_name: str, container_attribute: str = "audit_logs_container") -> Callable:
    """Create a dependency provider for a specific use case with tracing and monitoring.

    Args:
        use_case_name: The name of the use case to provide.
        container_attribute: The name of the container attribute to look in.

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
                # Get the container instance
                container_instance = getattr(container, container_attribute, None)
                if container_instance is None:
                    error_msg = f"Container attribute not found: {container_attribute}"
                    raise ValueError(error_msg)

                # Get the use case factory from the container
                use_case_factory = getattr(container_instance, use_case_name, None)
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
class AuditAction(str, Enum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    VIEW = "view"
    EXPORT = "export"
    IMPORT = "import"

class AuditTargetType(str, Enum):
    USER = "user"
    ORGANIZATION = "organization"
    ROLE = "role"
    PERMISSION = "permission"
    SYSTEM = "system"
    INTEGRATION = "integration"
    AUDIT_LOG = "audit_log"

class AuditLogCreateDTO(BaseModel):
    action: AuditAction = Field(..., description="Action performed")
    target_type: AuditTargetType = Field(..., description="Type of target entity")
    target_id: Optional[UUID] = Field(None, description="ID of the target entity")
    actor_id: UUID = Field(..., description="ID of the user who performed the action")
    details: Dict[str, Any] = Field(default_factory=dict, description="Additional details about the action")
    ip_address: Optional[str] = Field(None, description="IP address from which the action was performed")
    user_agent: Optional[str] = Field(None, description="User agent of the client")
    timestamp: Optional[datetime] = Field(default_factory=datetime.utcnow, description="When the action occurred")

class AuditLogFilterDTO(BaseModel):
    start_time: Optional[datetime] = Field(None, description="Filter logs after this timestamp")
    end_time: Optional[datetime] = Field(None, description="Filter logs before this timestamp")
    action: Optional[AuditAction] = None
    target_type: Optional[AuditTargetType] = None
    target_id: Optional[UUID] = None
    actor_id: Optional[UUID] = None
    search: Optional[str] = Field(None, description="Search term to filter logs by details or target")

    @field_validator('end_time')
    @classmethod
    def validate_timestamps(cls, v: Optional[datetime], info: ValidationInfo) -> Optional[datetime]:
        values = info.data
        if v and 'start_time' in values and values['start_time'] and v < values['start_time']:
            raise ValueError('end_time must be after start_time')
        if v and v > datetime.now(timezone.utc) + timedelta(minutes=5):  # Allow for small clock skew
            raise ValueError('end_time cannot be in the future')
        return v

class AuditLogResponseDTO(AuditLogCreateDTO):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Common dependencies
async def get_audit_log(
    log_id: UUID,
    current_user: User = Depends(require_admin),
    get_use_case=Depends(_provide_use_case("get_audit_log_by_id")),
) -> Any:
    """Get audit log by ID with proper error handling and tracing.

    Args:
        log_id: The ID of the audit log to retrieve
        current_user: The authenticated admin user
        get_use_case: The injected use case for retrieving audit logs

    Returns:
        The requested audit log

    Raises:
        HTTPException: If the log is not found or access is denied
    """
    # Get request ID from context
    request_ctx = request_context_var.get()
    request_id = request_ctx.request_id if request_ctx else "unknown"

    with tracer.start_as_current_span("get_audit_log_dependency") as span:
        span.set_attributes({
            "audit_log.id": str(log_id),
            "http.request_id": request_id,
            "user.id": str(current_user.id) if current_user else "anonymous"
        })

        try:
            log_entry = await get_use_case.execute(log_id)
            if not log_entry:
                error_msg = f"Audit log not found with ID: {log_id}"
                logger.warning(error_msg)
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=error_msg
                )

            return log_entry

        except HTTPException:
            raise
        except Exception as e:
            error_msg = f"Error retrieving audit log {log_id}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while retrieving the audit log"
            )

async def list_audit_logs(
    filters: AuditLogFilterDTO,
    limit: int = 100,
    offset: int = 0,
    current_user: User = Depends(require_admin),
    list_use_case=Depends(_provide_use_case("search_audit_logs")),
) -> List[Any]:
    """List audit logs with filtering and pagination.

    Args:
        filters: Filter criteria for the logs
        limit: Maximum number of results to return
        offset: Number of results to skip
        current_user: The authenticated admin user
        list_use_case: The injected use case for listing audit logs

    Returns:
        A paginated list of audit logs
    """
    # Get request ID from context
    request_ctx = request_context_var.get()
    request_id = request_ctx.request_id if request_ctx else "unknown"

    with tracer.start_as_current_span("list_audit_logs_dependency") as span:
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
            error_msg = f"Error listing audit logs: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while listing audit logs"
            )

async def create_audit_log(
    log_data: AuditLogCreateDTO,
    current_user: User = Depends(require_authenticated),
    create_use_case=Depends(_provide_use_case("create_audit_log")),
) -> Any:
    """Create a new audit log entry.

    Args:
        log_data: The audit log data
        current_user: The authenticated user
        create_use_case: The injected use case for creating audit logs

    Returns:
        The created audit log
    """
    # Get request ID from context
    request_ctx = request_context_var.get()
    request_id = request_ctx.request_id if request_ctx else "unknown"
    ip_address = request_ctx.ip if request_ctx else None
    user_agent = request_ctx.ua if request_ctx else None

    with tracer.start_as_current_span("create_audit_log_dependency") as span:
        span.set_attributes({
            "http.request_id": request_id,
            "user.id": str(current_user.id) if current_user else "anonymous",
            "audit_log.action": log_data.action,
            "audit_log.target_type": log_data.target_type
        })

        try:
            # Add request context to log data
            log_data_dict = log_data.dict()
            log_data_dict["ip_address"] = ip_address
            log_data_dict["user_agent"] = user_agent

            return await create_use_case.execute(**log_data_dict)

        except ValueError as e:
            error_msg = f"Invalid audit log data: {str(e)}"
            logger.warning(error_msg)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg
            )
        except Exception as e:
            error_msg = f"Error creating audit log: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while creating the audit log"
            )

# Export common dependencies for easier imports
__all__ = [
    "get_audit_log",
    "list_audit_logs",
    "create_audit_log",
    "AuditLogCreateDTO",
    "AuditLogFilterDTO",
    "AuditLogResponseDTO",
    "AuditAction",
    "AuditTargetType"
]
