"""Notification event handler for triggering notifications based on events."""

from __future__ import annotations

import logging
from typing import Any, Dict, List

from app.domain.enums.audit import AuditTargetTypeEnum
from app.domain.enums.notification import (
    NotificationEventTypeEnum,
    NotificationSeverityEnum,
)
from app.domain.shared.events import DomainEvent
from app.infrastructure.events.context import EventContext, EventResult
from app.infrastructure.events.handlers.base import ConditionalEventHandler

logger = logging.getLogger(__name__)


class NotificationEventHandler(ConditionalEventHandler):
    """Event handler that triggers notifications based on event rules."""

    def __init__(
        self,
        notification_service=None,
        enabled: bool = True,
        event_types: List[str] | None = None,
        severities: List[Any] | None = None,
        actions: List[Any] | None = None,
        **kwargs,
    ):
        super().__init__(
            name="NotificationEventHandler",
            enabled=enabled,
            event_types=event_types,
            severities=severities,
            actions=actions,
        )
        self._notification_service = notification_service

    async def can_handle(self, event: DomainEvent) -> bool:
        """Check if event should trigger notifications."""
        if not await super().can_handle(event):
            return False

        # Additional notification-specific logic
        event_data = self._get_event_data(event)

        # Only handle events with sufficient severity for notifications
        severity = event_data.get("severity")
        if severity:
            # Map audit severity to notification severity
            notification_severity = self._map_severity(severity)
            return notification_severity in [
                NotificationSeverityEnum.WARNING,
                NotificationSeverityEnum.ERROR,
                NotificationSeverityEnum.CRITICAL,
            ]

        return True

    async def handle(self, event: DomainEvent, context: EventContext) -> EventResult:
        """Handle event by triggering appropriate notifications."""
        try:
            event_data = self._get_event_data(event)
            notification_type = self._determine_notification_type(event)
            notification_severity = self._map_severity(event_data.get("severity"))

            # Prepare notification data
            notification_data = {
                "event_type": self._get_event_type(event),
                "event_data": event_data,
                "severity": notification_severity,
                "notification_type": notification_type,
                "correlation_id": context.correlation_id,
                "occurred_at": event_data.get("occurred_at"),
                "actor_admin_id": event_data.get("actor_admin_id"),
                "actor_org_user_id": event_data.get("actor_org_user_id"),
                "organization_id": event_data.get("organization_id"),
                "action": event_data.get("action"),
                "target_type": getattr(event, "target_type", None),
                "target_id": getattr(event, "target_id", None),
            }

            # Trigger notification if service is available
            if self._notification_service:
                await self._trigger_notification(notification_data, context)
            else:
                logger.warning(
                    f"Notification service not available for event {context.event_id}. "
                    f"Event data: {notification_data}"
                )

            return EventResult.success(
                handler_name=self.name,
                message=f"Notification triggered for event {event.__class__.__name__}",
                metadata={"notification_data": notification_data},
            )

        except Exception as e:
            logger.error(
                f"Failed to handle notification for event {context.event_id}: {str(e)}"
            )
            return EventResult.failure(
                handler_name=self.name,
                error=e,
                message=f"Failed to trigger notification: {str(e)}",
            )

    def _determine_notification_type(
        self, event: DomainEvent
    ) -> NotificationEventTypeEnum:
        """Determine notification event type based on event."""
        event_name = self._get_event_type(event)

        # Map event types to notification event types
        if "Login" in event_name and "Failed" in event_name:
            return NotificationEventTypeEnum.SECURITY_ALERT
        elif "Password" in event_name and "Changed" in event_name:
            return NotificationEventTypeEnum.SECURITY_ALERT
        elif "Created" in event_name:
            return NotificationEventTypeEnum.USER_INVITED
        elif "Role" in event_name or "Permission" in event_name:
            return NotificationEventTypeEnum.AUDIT_EVENT
        else:
            return NotificationEventTypeEnum.AUDIT_EVENT

    def _map_severity(self, severity: Any) -> NotificationSeverityEnum:
        """Map audit event severity to notification severity."""
        if severity is None:
            return NotificationSeverityEnum.INFO

        severity_str = str(severity).lower()

        if severity_str in ["critical", "high"]:
            return NotificationSeverityEnum.CRITICAL
        elif severity_str in ["error", "medium"]:
            return NotificationSeverityEnum.ERROR
        elif severity_str in ["warning", "low"]:
            return NotificationSeverityEnum.WARNING
        else:
            return NotificationSeverityEnum.INFO

    async def _trigger_notification(
        self, notification_data: Dict[str, Any], context: EventContext
    ) -> None:
        """Trigger notification using the notification service."""
        # This would integrate with the notification system
        # For now, we'll log the notification data
        logger.info(
            f"Would trigger notification: {notification_data['notification_type'].value} "
            f"with severity {notification_data['severity'].value} "
            f"for event {context.event_id}"
        )

        # TODO: Integrate with actual notification service when available
        # Example:
        # await self._notification_service.create_notification(
        #     event_type=notification_data["notification_type"],
        #     severity=notification_data["severity"],
        #     target_type=self._determine_target_type(notification_data),
        #     target_id=self._determine_target_id(notification_data),
        #     data=notification_data,
        #     session=context.session
        # )

    def _determine_target_type(self, notification_data: Dict[str, Any]) -> str:
        """Determine notification target type."""
        if notification_data.get("organization_id"):
            return AuditTargetTypeEnum.ORGANIZATION.value
        elif notification_data.get("actor_admin_id"):
            return AuditTargetTypeEnum.ADMIN_USER.value
        elif notification_data.get("actor_org_user_id"):
            return AuditTargetTypeEnum.ORG_USER.value
        else:
            return AuditTargetTypeEnum.SYSTEM.value

    def _determine_target_id(self, notification_data: Dict[str, Any]) -> str:
        """Determine notification target ID."""
        if notification_data.get("organization_id"):
            return str(notification_data["organization_id"])
        elif notification_data.get("actor_admin_id"):
            return str(notification_data["actor_admin_id"])
        elif notification_data.get("actor_org_user_id"):
            return str(notification_data["actor_org_user_id"])
        else:
            return "system"
