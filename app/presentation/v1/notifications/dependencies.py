"""Dependency injection providers for Notifications endpoints.

This module contains FastAPI dependency providers that wire up the application's
dependency injection container to the API endpoints.
"""
import logging
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
from uuid import UUID

from dependency_injector.wiring import inject, Provide
from fastapi import Depends, HTTPException, status
from opentelemetry import trace
from pydantic import BaseModel, Field, field_validator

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
                use_case_factory = getattr(container.notifications, use_case_name, None)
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
class NotificationStatus(str, Enum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    CANCELLED = "cancelled"

class NotificationPriority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"

class NotificationType(str, Enum):
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    WEBHOOK = "webhook"
    IN_APP = "in_app"

class NotificationCreateDTO(BaseModel):
    recipient_id: UUID = Field(..., description="ID of the notification recipient")
    type: NotificationType = Field(..., description="Type of notification")
    title: str = Field(..., min_length=1, max_length=200, description="Notification title")
    message: str = Field(..., min_length=1, max_length=2000, description="Notification message")
    priority: NotificationPriority = Field(NotificationPriority.NORMAL, description="Notification priority")
    scheduled_at: Optional[datetime] = Field(None, description="When the notification is scheduled for")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    template_id: Optional[UUID] = Field(None, description="ID of the notification template")

    @field_validator('scheduled_at')
    @classmethod
    def validate_scheduled_at(cls, v):
        if v and v < datetime.now(timezone.utc):
            raise ValueError("Scheduled time cannot be in the past")
        return v

class NotificationUpdateDTO(BaseModel):
    status: Optional[NotificationStatus] = None
    sent_at: Optional[datetime] = None
    error_message: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

class NotificationResponseDTO(NotificationCreateDTO):
    id: UUID
    status: NotificationStatus
    created_at: datetime
    updated_at: datetime
    sent_at: Optional[datetime]
    error_message: Optional[str]
    created_by: Optional[UUID]

    class Config:
        from_attributes = True


# Common dependencies
async def get_notification(
    notification_id: UUID,
    current_user: User = Depends(require_authenticated),
    get_use_case=Depends(_provide_use_case("get_notification_use_case")),
) -> Any:
    """Get notification by ID with proper error handling and tracing."""

    # Get request ID from context
    request_ctx = request_context_var.get()
    request_id = request_ctx.request_id if request_ctx else "unknown"

    with tracer.start_as_current_span("get_notification_dependency") as span:
        span.set_attributes({
            "notification.id": str(notification_id),
            "http.request_id": request_id,
            "user.id": str(current_user.id) if current_user else "anonymous"
        })

        try:
            notification = await get_use_case.execute(notification_id)
            if not notification:
                error_msg = f"Notification not found with ID: {notification_id}"
                logger.warning(error_msg)
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=error_msg
                )

            return notification

        except HTTPException:
            raise
        except Exception as e:
            error_msg = f"Error retrieving notification {notification_id}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while retrieving the notification"
            )

async def list_notifications(
    status: Optional[NotificationStatus] = None,
    type: Optional[NotificationType] = None,
    priority: Optional[NotificationPriority] = None,
    recipient_id: Optional[UUID] = None,
    limit: int = 100,
    offset: int = 0,
    current_user: User = Depends(require_authenticated),
    list_use_case=Depends(_provide_use_case("list_notifications_use_case")),
) -> List[Any]:
    """List notifications with filtering and pagination."""

    # Get request ID from context
    request_ctx = request_context_var.get()
    request_id = request_ctx.request_id if request_ctx else "unknown"

    with tracer.start_as_current_span("list_notifications_dependency") as span:
        span.set_attributes({
            "http.request_id": request_id,
            "user.id": str(current_user.id) if current_user else "anonymous",
            "filter.status": status.value if status else None,
            "filter.type": type.value if type else None,
            "filter.priority": priority.value if priority else None,
            "filter.recipient_id": str(recipient_id) if recipient_id else None,
            "pagination.limit": limit,
            "pagination.offset": offset
        })

        try:
            # Non-admin users can only see their own notifications
            if not current_user.is_admin and recipient_id and recipient_id != current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Not authorized to view notifications for other users"
                )

            return await list_use_case.execute(
                status=status,
                type=type,
                priority=priority,
                recipient_id=recipient_id or current_user.id,
                limit=min(limit, 1000),  # Enforce maximum limit
                offset=offset
            )

        except HTTPException:
            raise
        except Exception as e:
            error_msg = f"Error listing notifications: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while listing notifications"
            )

async def create_notification(
    notification_data: NotificationCreateDTO,
    current_user: User = Depends(require_admin),
    create_use_case=Depends(_provide_use_case("create_notification_use_case")),
) -> Any:
    """Create a new notification."""

    # Get request ID from context
    request_ctx = request_context_var.get()
    request_id = request_ctx.request_id if request_ctx else "unknown"

    with tracer.start_as_current_span("create_notification_dependency") as span:
        span.set_attributes({
            "http.request_id": request_id,
            "user.id": str(current_user.id) if current_user else "anonymous",
            "notification.type": notification_data.type,
            "notification.priority": notification_data.priority
        })

        try:
            # Add created_by to notification data
            notification_data_dict = notification_data.dict()
            if current_user:
                notification_data_dict["created_by"] = current_user.id

            return await create_use_case.execute(**notification_data_dict)

        except ValueError as e:
            error_msg = f"Invalid notification data: {str(e)}"
            logger.warning(error_msg)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg
            )
        except Exception as e:
            error_msg = f"Error creating notification: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while creating the notification"
            )

async def mark_notification_as_read(
    notification_id: UUID,
    current_user: User = Depends(require_authenticated),
    mark_read_use_case=Depends(_provide_use_case("mark_notification_as_read_use_case")),
) -> Any:
    """Mark a notification as read."""

    # Get request ID from context
    request_ctx = request_context_var.get()
    request_id = request_ctx.request_id if request_ctx else "unknown"

    with tracer.start_as_current_span("mark_notification_as_read_dependency") as span:
        span.set_attributes({
            "notification.id": str(notification_id),
            "http.request_id": request_id,
            "user.id": str(current_user.id) if current_user else "anonymous"
        })

        try:
            result = await mark_read_use_case.execute(
                notification_id=notification_id,
                user_id=current_user.id
            )
            if not result:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Notification with ID {notification_id} not found"
                )
            return result

        except HTTPException:
            raise
        except Exception as e:
            error_msg = f"Error marking notification {notification_id} as read: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while marking the notification as read"
            )

# Export common dependencies for easier imports
__all__ = [
    "get_notification",
    "list_notifications",
    "create_notification",
    "mark_notification_as_read",
    "NotificationCreateDTO",
    "NotificationUpdateDTO",
    "NotificationResponseDTO",
    "NotificationStatus",
    "NotificationPriority",
    "NotificationType"
]
