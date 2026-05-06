"""Use case for saving user dashboard layout."""
from __future__ import annotations

from typing import Any

from loguru import logger

from app.application.user_dashboard_preferences.dto.request import SaveDashboardLayoutDTO
from app.application.user_dashboard_preferences.dto.response import (
    SaveDashboardLayoutResponseDTO,
    DashboardLayoutResponseDTO,
    DashboardSectionResponseDTO,
)
from app.domain.user_dashboard_preferences.entities import UserDashboardPreferences
from app.domain.user_dashboard_preferences.interfaces import UserDashboardPreferencesRepositoryInterface
from app.domain.enums.user_type import UserType
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork


class SaveDashboardLayoutUseCase:
    """Use case for saving user dashboard layout preferences."""

    def __init__(
        self,
        repository: UserDashboardPreferencesRepositoryInterface,
        unit_of_work: UnitOfWork,
        logger_instance: Any = None,
    ):
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger_instance or logger

    async def execute(
        self,
        user_id: int,
        user_type: UserType,
        dto: SaveDashboardLayoutDTO,
    ) -> SaveDashboardLayoutResponseDTO:
        """Save dashboard layout for a user.

        Args:
            user_id: ID of the user
            user_type: Type of user (admin or org_user)
            dto: Dashboard layout data

        Returns:
            SaveDashboardLayoutResponseDTO: Result of the operation
        """
        try:
            async with self._unit_of_work:
                # Convert DTOs to domain entities
                preferences = []
                for section_dto in dto.sections:
                    preference = UserDashboardPreferences(
                        user_id=user_id,
                        user_type=user_type,
                        section_id=section_dto.section_id,
                        position=section_dto.position,
                        is_visible=section_dto.is_visible,
                        width=section_dto.width,
                        height=section_dto.height,
                        configuration=section_dto.configuration or {},
                    )
                    preferences.append(preference)

                # Bulk upsert all preferences
                saved_preferences = await self._repository.bulk_upsert(preferences)
                await self._unit_of_work.commit()

                # Convert to response DTOs
                section_responses = [
                    DashboardSectionResponseDTO(
                        id=pref.id or 0,
                        section_id=pref.section_id,
                        position=pref.position,
                        is_visible=pref.is_visible,
                        width=pref.width,
                        height=pref.height,
                        configuration=pref.configuration or {},
                        created_at=pref.created_at,
                        updated_at=pref.updated_at,
                    )
                    for pref in saved_preferences
                ]

                layout_response = DashboardLayoutResponseDTO(
                    user_id=user_id,
                    user_type=user_type.value,
                    sections=sorted(section_responses, key=lambda x: x.position),
                )

                self._logger.info(
                    f"Dashboard layout saved for user {user_id} ({user_type.value})",
                    extra={"user_id": user_id, "user_type": user_type.value, "sections_count": len(section_responses)},
                )

                return SaveDashboardLayoutResponseDTO(
                    success=True,
                    message="Dashboard layout saved successfully",
                    layout=layout_response,
                )

        except Exception as e:
            # Safely format error message to avoid % formatting issues
            error_msg = str(e) if e else "Unknown error"
            # Replace % with %% to prevent formatting errors
            safe_error_msg = error_msg.replace("%", "%%")
            
            self._logger.error(
                "Error saving dashboard layout: {error}",
                error=safe_error_msg,
                extra={"user_id": user_id, "user_type": user_type.value},
                exc_info=True,
            )
            return SaveDashboardLayoutResponseDTO(
                success=False,
                message=f"Failed to save dashboard layout: {error_msg}",
                layout=None,
            )
