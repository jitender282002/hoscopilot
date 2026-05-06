"""Dependency injection providers for Notification Rules endpoints.

This module contains FastAPI dependency providers that wire up the application's
dependency injection container to the API endpoints.
"""
import logging
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional
from uuid import UUID

from dependency_injector.wiring import inject, Provide
from fastapi import Depends, HTTPException, Request, status
from opentelemetry import trace
from pydantic import BaseModel, Field

from app.bootstrap.application import ApplicationContainer
from app.core.auth import require_authenticated, require_admin
from app.domain.admin_users.entities import AdminUser as User
from app.application.notification_rules.dto.response import (
    CreateNotificationRuleDTO as AppCreateNotificationRuleDTO,
)
from app.domain.notification_rules.entities import (
    NotificationChannel,
    NotificationPriority,
)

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
                use_case_factory = getattr(container.notification_rules, use_case_name, None)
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
class NotificationType(str, Enum):
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    WEBHOOK = "webhook"

class NotificationRuleCondition(BaseModel):
    field: str = Field(..., min_length=1, description="Field to evaluate")
    operator: str = Field(..., description="Comparison operator")
    value: Any = Field(..., description="Value to compare against")

class NotificationRuleCreateDTO(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Rule name")
    description: Optional[str] = Field(None, max_length=500, description="Rule description")
    event_type: str = Field(..., description="Event type to trigger rule")
    notification_type: NotificationType = Field(..., description="Type of notification")
    priority: str = Field("medium", description="Priority level")
    conditions: List[NotificationRuleCondition] = Field(..., min_items=1, description="Rule conditions")
    recipients: List[str] = Field(..., min_items=1, description="Notification recipients")
    template_id: Optional[int] = Field(None, description="ID of the notification template")
    is_active: bool = Field(True, description="Whether the rule is active")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

class NotificationRuleUpdateDTO(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100, description="Rule name")
    description: Optional[str] = Field(None, max_length=500, description="Rule description")
    is_active: Optional[bool] = Field(None, description="Whether the rule is active")
    conditions: Optional[List[NotificationRuleCondition]] = Field(None, min_items=1, description="Rule conditions")
    recipients: Optional[List[str]] = Field(None, min_items=1, description="Notification recipients")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")

class NotificationRuleResponseDTO(NotificationRuleCreateDTO):
    id: UUID
    created_at: datetime
    updated_at: datetime
    created_by: Optional[UUID]

    class Config:
        from_attributes = True


# Common dependencies
async def get_notification_rule(
    rule_id: UUID,
    request: Request,
    current_user: User = Depends(require_authenticated),
    get_use_case=Depends(_provide_use_case("get_notification_rule_use_case")),
) -> Any:
    """Get notification rule by ID with proper error handling and tracing.

    Args:
        rule_id: The ID of the notification rule to retrieve
        request: The FastAPI request object
        current_user: The authenticated user
        get_use_case: The injected use case for retrieving notification rules

    Returns:
        The requested notification rule

    Raises:
        HTTPException: If the rule is not found or access is denied
    """
    with tracer.start_as_current_span("get_notification_rule_dependency") as span:
        span.set_attributes({
            "rule.id": str(rule_id),
            "http.request_id": request.state.request_id,
            "user.id": str(current_user.id) if current_user else "anonymous"
        })

        try:
            rule = await get_use_case.execute(rule_id)
            if not rule:
                error_msg = f"Notification rule not found with ID: {rule_id}"
                logger.warning(error_msg)
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=error_msg
                )

            # TODO: Add authorization check here if needed
            # if not has_permission(current_user, rule):
            #     raise HTTPException(
            #         status_code=status.HTTP_403_FORBIDDEN,
            #         detail="Not authorized to access this notification rule"
            #     )

            return rule

        except HTTPException:
            raise
        except Exception as e:
            error_msg = f"Error retrieving notification rule {rule_id}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while retrieving the notification rule"
            )

async def list_notification_rules(
    request: Request,
    is_active: Optional[bool] = None,
    notification_type: Optional[NotificationType] = None,
    limit: int = 100,
    offset: int = 0,
    current_user: User = Depends(require_authenticated),
    list_use_case=Depends(_provide_use_case("list_notification_rules_use_case")),
) -> List[Any]:
    """List notification rules with filtering and pagination.

    Args:
        request: The FastAPI request object
        is_active: Filter by active status
        notification_type: Filter by notification type
        limit: Maximum number of results to return
        offset: Number of results to skip
        current_user: The authenticated user
        list_use_case: The injected use case for listing notification rules

    Returns:
        A paginated list of notification rules
    """
    with tracer.start_as_current_span("list_notification_rules_dependency") as span:
        span.set_attributes({
            "http.request_id": request.state.request_id,
            "user.id": str(current_user.id) if current_user else "anonymous",
            "filter.is_active": is_active,
            "filter.notification_type": notification_type.value if notification_type else None,
            "pagination.limit": limit,
            "pagination.offset": offset
        })

        try:
            return await list_use_case.execute(
                is_active=is_active,
                notification_type=notification_type,
                limit=min(limit, 1000),  # Enforce maximum limit
                offset=offset
            )

        except Exception as e:
            error_msg = f"Error listing notification rules: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while listing notification rules"
            )

async def create_notification_rule(
    request: Request,
    rule_data: NotificationRuleCreateDTO,
    current_user: User = Depends(require_admin),
    create_use_case=Depends(_provide_use_case("create_notification_rule_use_case")),
) -> Any:
    """Create a new notification rule."""
    with tracer.start_as_current_span("create_notification_rule_dependency") as span:
        span.set_attributes({
            "http.request_id": request.state.request_id,
            "user.id": str(current_user.id) if current_user else "anonymous",
            "rule.name": rule_data.name,
            "rule.notification_type": rule_data.notification_type.value
        })

        try:
            organization_id = 1
            if current_user and getattr(current_user, "organization_id", None):
                organization_id = current_user.organization_id

            final_conditions = {c.field: c.value for c in rule_data.conditions}
            final_conditions["recipient_users"] = rule_data.recipients

            app_dto = AppCreateNotificationRuleDTO(
                name=rule_data.name,
                description=rule_data.description,
                event_type=rule_data.event_type,
                channel=NotificationChannel(rule_data.notification_type.value),
                priority=NotificationPriority(rule_data.priority),
                template_id=rule_data.template_id,
                conditions=final_conditions,
                is_active=rule_data.is_active,
                organization_id=organization_id
            )

            return await create_use_case.execute(app_dto)

        except ValueError as e:
            error_msg = f"Invalid notification rule data: {str(e)}"
            logger.warning(error_msg)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg
            )
        except Exception as e:
            error_msg = f"Error creating notification rule: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while creating the notification rule"
            )

async def update_notification_rule(
    rule_id: int,
    rule_data: NotificationRuleUpdateDTO,
    request: Request,
    current_user: User = Depends(require_admin),
    update_use_case=Depends(_provide_use_case("update_notification_rule_use_case")),
) -> Any:
    """Update an existing notification rule."""
    with tracer.start_as_current_span("update_notification_rule_dependency") as span:
        span.set_attributes({
            "http.request_id": request.state.request_id,
            "user.id": str(current_user.id) if current_user else "anonymous",
            "rule.id": str(rule_id)
        })

        try:
            return await update_use_case.execute(rule_id, rule_data)
        except Exception as e:
            error_msg = f"Error updating notification rule: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while updating the notification rule"
            )

async def delete_notification_rule(
    rule_id: int,
    request: Request,
    current_user: User = Depends(require_admin),
    delete_use_case=Depends(_provide_use_case("delete_notification_rule_use_case")),
) -> None:
    """Delete a notification rule."""
    with tracer.start_as_current_span("delete_notification_rule_dependency") as span:
        span.set_attributes({
            "http.request_id": request.state.request_id,
            "user.id": str(current_user.id) if current_user else "anonymous",
            "rule.id": str(rule_id)
        })

        try:
            # Delete use case likely returns None.
            # But wait, checking use case signature. 
            # I haven't implemented delete use case yet in container or use case file?
            # I checked `dependencies.py` didn't have it.
            # I checked `rules/use_cases/` directory and it HAD `delete`?
            # Step 1102: create, get, list, test, update.
            # NO delete_notification_rule.py in Step 1102 output!
            # So Delete Use Case DOES NOT EXIST.
            # I must Create it.
            await delete_use_case.execute(rule_id)
            return None
        except Exception as e:
            error_msg = f"Error deleting notification rule: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while deleting the notification rule"
            )

# Export common dependencies for easier imports
__all__ = [
    "get_notification_rule",
    "list_notification_rules",
    "create_notification_rule",
    "NotificationRuleCreateDTO",
    "NotificationRuleUpdateDTO",
    "NotificationRuleResponseDTO",
    "NotificationType",
    "NotificationRuleCondition"
]
