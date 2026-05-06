from typing import Any

from loguru import logger

from app.application.user_notification_preferences.dto.request import UpdateNotificationPreferencesDTO
from app.application.user_notification_preferences.dto.response import (
    UpdateNotificationPreferencesResponseDTO,
    NotificationPreferencesResponseDTO,
)
from app.domain.enums.user_type import UserType
from app.domain.user_notification_preferences.interfaces import UserNotificationPreferencesRepositoryInterface
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork


class UpdateNotificationPreferencesUseCase:
    """Use case for updating user notification preferences."""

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
        self, user_id: int, user_type: UserType, dto: UpdateNotificationPreferencesDTO
    ) -> UpdateNotificationPreferencesResponseDTO:
        """
        Update notification preferences for a specific user.

        Args:
            user_id: The ID of the user.
            user_type: The type of the user (Admin or OrgUser).
            dto: The data transfer object containing the preferences.

        Returns:
            A response DTO indicating the success of the operation.
        """
        try:
            async with self._unit_of_work:
                # Get existing preferences or create new
                existing = await self._repository.get_by_user(user_id, user_type)
                
                if existing:
                    # Update existing preferences
                    updated = existing.patch(
                        send_to_dashboard=dto.send_to_dashboard,
                        # Future scope - only update if provided
                        send_to_email=dto.send_to_email if dto.send_to_email is not None else existing.send_to_email,
                        denial_trend_enabled=dto.denial_trend_enabled if dto.denial_trend_enabled is not None else existing.denial_trend_enabled,
                        cash_flow_enabled=dto.cash_flow_enabled if dto.cash_flow_enabled is not None else existing.cash_flow_enabled,
                    )
                    saved_preferences = await self._repository.upsert(updated)
                else:
                    # Create new preferences
                    from app.domain.user_notification_preferences.entities import UserNotificationPreferences
                    new_preferences = UserNotificationPreferences(
                        user_id=user_id,
                        user_type=user_type,
                        send_to_dashboard=dto.send_to_dashboard,
                        send_to_email=dto.send_to_email,
                        denial_trend_enabled=dto.denial_trend_enabled,
                        cash_flow_enabled=dto.cash_flow_enabled,
                    )
                    saved_preferences = await self._repository.upsert(new_preferences)
                
                await self._unit_of_work.commit()

                # Convert to response DTO
                preferences_response = NotificationPreferencesResponseDTO(
                    user_id=saved_preferences.user_id,
                    user_type=saved_preferences.user_type.value,
                    send_to_dashboard=saved_preferences.send_to_dashboard,
                    send_to_email=saved_preferences.send_to_email,
                    denial_trend_enabled=saved_preferences.denial_trend_enabled,
                    cash_flow_enabled=saved_preferences.cash_flow_enabled,
                    created_at=saved_preferences.created_at,
                    updated_at=saved_preferences.updated_at,
                )

                self._logger.info(
                    "Notification preferences updated for user {user_id} ({user_type})",
                    user_id=user_id,
                    user_type=user_type.value,
                    extra={"send_to_dashboard": dto.send_to_dashboard},
                )
                
                return UpdateNotificationPreferencesResponseDTO(
                    success=True,
                    message="Notification preferences updated successfully",
                    preferences=preferences_response,
                )
        except Exception as e:
            error_msg = str(e) if e else "Unknown error"
            self._logger.error(
                "Error updating notification preferences: {error}",
                error=error_msg,
                exc_info=True,
                extra={"user_id": user_id, "user_type": user_type.value},
            )
            return UpdateNotificationPreferencesResponseDTO(
                success=False,
                message=f"Failed to update notification preferences: {error_msg}",
                preferences=None,
            )
