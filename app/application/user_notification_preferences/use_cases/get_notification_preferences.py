from typing import Any

from loguru import logger

from app.application.user_notification_preferences.dto.response import NotificationPreferencesResponseDTO
from app.domain.enums.user_type import UserType
from app.domain.user_notification_preferences.interfaces import UserNotificationPreferencesRepositoryInterface
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork


class GetNotificationPreferencesUseCase:
    """Use case for retrieving user notification preferences."""

    def __init__(
        self,
        repository: UserNotificationPreferencesRepositoryInterface,
        unit_of_work: UnitOfWork,
        logger_instance: Any = None,
    ) -> None:
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger_instance or logger

    async def execute(
        self,
        user_id: int,
        user_type: UserType,
    ) -> NotificationPreferencesResponseDTO:
        """
        Retrieve notification preferences for a specific user.

        Args:
            user_id: The ID of the user.
            user_type: The type of the user (Admin or OrgUser).

        Returns:
            A response DTO containing the user's notification preferences.
        """
        try:
            async with self._unit_of_work:
                preferences = await self._repository.get_by_user(user_id, user_type)

            # If no preferences exist, return defaults
            if not preferences:
                from app.domain.user_notification_preferences.entities import UserNotificationPreferences
                preferences = UserNotificationPreferences(
                    user_id=user_id,
                    user_type=user_type,
                    send_to_dashboard=True,  # Default to enabled
                )

            self._logger.info(
                "Notification preferences retrieved for user {user_id} ({user_type})",
                user_id=user_id,
                user_type=user_type.value,
            )
            
            return NotificationPreferencesResponseDTO(
                user_id=preferences.user_id,
                user_type=preferences.user_type.value,
                send_to_dashboard=preferences.send_to_dashboard,
                send_to_email=preferences.send_to_email,
                denial_trend_enabled=preferences.denial_trend_enabled,
                cash_flow_enabled=preferences.cash_flow_enabled,
                created_at=preferences.created_at,
                updated_at=preferences.updated_at,
            )

        except Exception as e:
            error_msg = str(e) if e else "Unknown error"
            self._logger.error(
                "Error retrieving notification preferences: {error}",
                error=error_msg,
                exc_info=True,
                extra={"user_id": user_id, "user_type": user_type.value},
            )
            # Return defaults on error
            from app.domain.user_notification_preferences.entities import UserNotificationPreferences
            from datetime import datetime, timezone
            default_prefs = UserNotificationPreferences(
                user_id=user_id,
                user_type=user_type,
                send_to_dashboard=True,
            )
            return NotificationPreferencesResponseDTO(
                user_id=user_id,
                user_type=user_type.value,
                send_to_dashboard=True,
                send_to_email=None,
                denial_trend_enabled=None,
                cash_flow_enabled=None,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
            )
