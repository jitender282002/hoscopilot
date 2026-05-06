from typing import Any
from uuid import uuid4
from datetime import datetime, timezone

from loguru import logger

from app.domain.enums.user_type import UserType
from app.domain.notifications.entities import Notification
from app.domain.shared.mixins.timestamps import utcnow
from app.domain.notifications.interfaces import NotificationsRepositoryInterface
from app.domain.user_notification_preferences.interfaces import UserNotificationPreferencesRepositoryInterface
from app.infrastructure.realtime.websocket_manager import websocket_manager
from app.infrastructure.realtime.sse_manager import sse_manager
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork


class TriggerTestNotificationUseCase:
    """Use case for triggering a test notification to verify the notification system."""

    def __init__(
        self,
        notification_repository: NotificationsRepositoryInterface,
        preferences_repository: UserNotificationPreferencesRepositoryInterface,
        unit_of_work: UnitOfWork,
        logger_instance: Any = None,
    ) -> None:
        self._notification_repository = notification_repository
        self._preferences_repository = preferences_repository
        self._unit_of_work = unit_of_work
        self._logger = logger_instance or logger

    async def execute(
        self,
        user_id: int,
        user_type: UserType,
        title: str = "Test Notification",
        message: str = "This is a test notification to verify the notification system is working correctly.",
    ) -> dict:
        """
        Trigger a test notification for the user.

        Args:
            user_id: The ID of the user.
            user_type: The type of the user (Admin or OrgUser).
            title: Optional custom title for the test notification.
            message: Optional custom message for the test notification.

        Returns:
            A dictionary with notification details and delivery status.
        """
        try:
            async with self._unit_of_work:
                # 1. Check user's notification preferences
                preferences = await self._preferences_repository.get_by_user(user_id, user_type)
                
                # Default to enabled if preferences don't exist
                send_to_dashboard = True
                if preferences:
                    send_to_dashboard = preferences.send_to_dashboard
                
                # 2. Create notification entity
                notification = Notification(
                    user_id=user_id,
                    title=title,
                    message=message,
                    notification_type="test",
                    is_read=False,
                    id=str(uuid4()),
                    created_at=datetime.now(timezone.utc),
                )
                
                # 3. Store notification in database
                created_notification = await self._notification_repository.create(notification)
                
                # 4. Send to dashboard via SSE (Server-Sent Events) if enabled
                dashboard_sent = False
                if send_to_dashboard:
                    try:
                        # Use user-specific channel for notifications
                        channel = f"user_{user_id}_notifications"
                        
                        notification_message = {
                            "type": "notification",
                            "id": created_notification.id,
                            "title": created_notification.title,
                            "message": created_notification.message,
                            "notification_type": created_notification.notification_type,
                            "is_read": created_notification.is_read,
                            "created_at": created_notification.created_at.isoformat(),
                        }
                        
                        # Broadcast notification via SSE (preferred for one-way communication)
                        await sse_manager.broadcast(
                            channel=channel,
                            message=notification_message
                        )
                        
                        # Also broadcast via WebSocket for backward compatibility
                        await websocket_manager.broadcast(
                            channel=channel,
                            message=notification_message
                        )
                        
                        dashboard_sent = True
                        
                        self._logger.info(
                            "Test notification sent to dashboard via SSE",
                            extra={
                                "user_id": user_id,
                                "user_type": user_type.value,
                                "notification_id": created_notification.id,
                                "channel": channel,
                            },
                        )
                    except Exception as e:
                        self._logger.warning(
                            "Failed to send test notification via SSE: {error}",
                            error=str(e),
                            extra={
                                "user_id": user_id,
                                "notification_id": created_notification.id,
                            },
                        )
                
                await self._unit_of_work.commit()
                
                return {
                    "success": True,
                    "message": "Test notification triggered successfully",
                    "notification": {
                        "id": created_notification.id,
                        "title": created_notification.title,
                        "message": created_notification.message,
                        "notification_type": created_notification.notification_type,
                        "is_read": created_notification.is_read,
                        "created_at": created_notification.created_at.isoformat(),
                    },
                    "delivery": {
                        "send_to_dashboard_enabled": send_to_dashboard,
                        "dashboard_sent": dashboard_sent,
                        "sse_channel": f"user_{user_id}_notifications" if send_to_dashboard else None,
                        "sse_endpoint": "/api/v1/dashboard/notifications/stream" if send_to_dashboard else None,
                    },
                }
        except Exception as e:
            error_msg = str(e) if e else "Unknown error"
            self._logger.error(
                "Error triggering test notification: {error}",
                error=error_msg,
                exc_info=True,
                extra={"user_id": user_id, "user_type": user_type.value},
            )
            return {
                "success": False,
                "message": f"Failed to trigger test notification: {error_msg}",
                "notification": None,
                "delivery": None,
            }
