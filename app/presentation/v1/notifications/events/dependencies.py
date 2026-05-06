"""Dependency injection providers for Notification Events endpoints.

This module contains FastAPI dependency providers that wire up the application's
dependency injection container to the API endpoints.
"""
import logging
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
from uuid import UUID

from dependency_injector.wiring import inject, Provide
from fastapi import Depends, HTTPException, Request, status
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

def _provide_use_case(use_case_name: str) -> Callable:
    """Create a dependency provider for a specific use case with tracing and monitoring.

    Args:
        use_case_name: The name of the use case to provide.

    Returns:
        A dependency provider function that can be used with FastAPI's Depends().
    """
    @inject
    async def provider(
        request: Request,
        container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
    ) -> Any:
        # Track dependency usage
        _track_dependency_usage(use_case_name)

        # Create a span for this dependency
        with tracer.start_as_current_span(f"dependency.{use_case_name}") as span:
            span.set_attribute("http.request_id", request.state.request_id)
            span.set_attribute("dependency.name", use_case_name)

            try:
                # Get the use case factory from the container
                use_case_factory = getattr(container.notification_events, use_case_name, None)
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
class EventType(str, Enum):
    USER_CREATED = "user_created"
    USER_UPDATED = "user_updated"
    USER_DELETED = "user_deleted"
    LOGIN_FAILED = "login_failed"
    PASSWORD_CHANGED = "password_changed"
    SYSTEM_ALERT = "system_alert"
    INTEGRATION_FAILURE = "integration_failure"
    TASK_COMPLETED = "task_completed"
    DEADLINE_APPROACHING = "deadline_approaching"

class EventSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

class NotificationEventCreateDTO(BaseModel):
    event_type: EventType = Field(..., description="Type of the event")
    severity: EventSeverity = Field(..., description="Severity level of the event")
    source: str = Field(..., min_length=1, max_length=100, description="Source of the event")
    title: str = Field(..., min_length=1, max_length=200, description="Event title")
    description: str = Field(..., min_length=1, max_length=1000, description="Event description")
    entity_id: Optional[UUID] = Field(None, description="ID of the entity related to the event")
    entity_type: Optional[str] = Field(None, description="Type of the entity")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional event metadata")
    occurred_at: Optional[datetime] = Field(default_factory=datetime.utcnow, description="When the event occurred")

class NotificationEventFilterDTO(BaseModel):
    event_type: Optional[EventType] = None
    severity: Optional[EventSeverity] = None
    source: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    entity_id: Optional[UUID] = None
    entity_type: Optional[str] = None

    @field_validator('end_time')
    @classmethod
    def validate_timestamps(cls, v, values):
        if v and 'start_time' in values and values['start_time'] and v < values['start_time']:
            raise ValueError('end_time must be after start_time')
        if v and v > datetime.now(timezone.utc) + timedelta(minutes=5):  # Allow for small clock skew
            raise ValueError('end_time cannot be in the future')
        return v

class NotificationEventResponseDTO(NotificationEventCreateDTO):
    id: UUID
    created_at: datetime
    updated_at: datetime
    processed_at: Optional[datetime]
    is_processed: bool = False

    class Config:
        from_attributes = True


# Common dependencies
async def get_notification_event(
    event_id: UUID,
    request: Request,
    current_user: User = Depends(require_authenticated),
    get_use_case=Depends(_provide_use_case("get_notification_event_use_case")),
) -> Any:
    """Get notification event by ID with proper error handling and tracing.

    Args:
        event_id: The ID of the notification event to retrieve
        request: The FastAPI request object
        current_user: The authenticated user
        get_use_case: The injected use case for retrieving notification events

    Returns:
        The requested notification event

    Raises:
        HTTPException: If the event is not found or access is denied
    """
    with tracer.start_as_current_span("get_notification_event_dependency") as span:
        span.set_attributes({
            "event.id": str(event_id),
            "http.request_id": request.state.request_id,
            "user.id": str(current_user.id) if current_user else "anonymous"
        })

        try:
            event = await get_use_case.execute(event_id)
            if not event:
                error_msg = f"Notification event not found with ID: {event_id}"
                logger.warning(error_msg)
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=error_msg
                )

            # TODO: Add authorization check here if needed
            # if not has_permission(current_user, event):
            #     raise HTTPException(
            #         status_code=status.HTTP_403_FORBIDDEN,
            #         detail="Not authorized to access this notification event"
            #     )

            return event

        except HTTPException:
            raise
        except Exception as e:
            error_msg = f"Error retrieving notification event {event_id}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while retrieving the notification event"
            )

async def list_notification_events(
    request: Request,
    filters: NotificationEventFilterDTO,
    limit: int = 100,
    offset: int = 0,
    current_user: User = Depends(require_authenticated),
    list_use_case=Depends(_provide_use_case("list_notification_events_use_case")),
) -> List[Any]:
    """List notification events with filtering and pagination.

    Args:
        request: The FastAPI request object
        filters: Filter criteria for the events
        limit: Maximum number of results to return
        offset: Number of results to skip
        current_user: The authenticated user
        list_use_case: The injected use case for listing notification events

    Returns:
        A paginated list of notification events
    """
    with tracer.start_as_current_span("list_notification_events_dependency") as span:
        span.set_attributes({
            "http.request_id": request.state.request_id,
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
            error_msg = f"Error listing notification events: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while listing notification events"
            )

async def create_notification_event(
    request: Request,
    event_data: NotificationEventCreateDTO,
    current_user: User = Depends(require_authenticated),
    create_use_case=Depends(_provide_use_case("create_notification_event_use_case")),
) -> Any:
    """Create a new notification event.

    Args:
        request: The FastAPI request object
        event_data: The notification event data
        current_user: The authenticated user
        create_use_case: The injected use case for creating notification events

    Returns:
        The created notification event
    """
    with tracer.start_as_current_span("create_notification_event_dependency") as span:
        span.set_attributes({
            "http.request_id": request.state.request_id,
            "user.id": str(current_user.id) if current_user else "anonymous",
            "event.type": event_data.event_type,
            "event.severity": event_data.severity,
            "event.source": event_data.source
        })

        try:
            # Add user context to event data
            event_data_dict = event_data.dict()
            if current_user:
                event_data_dict.setdefault("metadata", {})["user_id"] = str(current_user.id)

            return await create_use_case.execute(**event_data_dict)

        except ValueError as e:
            error_msg = f"Invalid notification event data: {str(e)}"
            logger.warning(error_msg)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg
            )
        except Exception as e:
            error_msg = f"Error creating notification event: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while creating the notification event"
            )

async def process_notification_event(
    event_id: UUID,
    request: Request,
    current_user: User = Depends(require_authenticated),
    process_use_case=Depends(_provide_use_case("process_notification_event_use_case")),
) -> Any:
    """Process a notification event (trigger notifications based on rules).

    Args:
        event_id: The ID of the notification event to process
        request: The FastAPI request object
        current_user: The authenticated user
        process_use_case: The injected use case for processing notification events

    Returns:
        The processed notification event
    """
    with tracer.start_as_current_span("process_notification_event_dependency") as span:
        span.set_attributes({
            "event.id": str(event_id),
            "http.request_id": request.state.request_id,
            "user.id": str(current_user.id) if current_user else "anonymous"
        })

        try:
            result = await process_use_case.execute(
                event_id=event_id,
                user_id=current_user.id
            )
            if not result:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Notification event with ID {event_id} not found"
                )
            return result

        except HTTPException:
            raise
        except ValueError as e:
            error_msg = f"Cannot process notification event {event_id}: {str(e)}"
            logger.warning(error_msg)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg
            )
        except Exception as e:
            error_msg = f"Error processing notification event {event_id}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while processing the notification event"
            )

# Export common dependencies for easier imports
__all__ = [
    "get_notification_event",
    "list_notification_events",
    "create_notification_event",
    "process_notification_event",
    "NotificationEventCreateDTO",
    "NotificationEventFilterDTO",
    "NotificationEventResponseDTO",
    "EventType",
    "EventSeverity"
]
