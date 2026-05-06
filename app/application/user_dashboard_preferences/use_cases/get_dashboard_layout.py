"""Use case for getting user dashboard layout."""
from __future__ import annotations

from typing import Any

from loguru import logger

from app.application.user_dashboard_preferences.dto.response import (
    DashboardLayoutResponseDTO,
    DashboardSectionResponseDTO,
)
from app.domain.user_dashboard_preferences.interfaces import UserDashboardPreferencesRepositoryInterface
from app.domain.enums.user_type import UserType


class GetDashboardLayoutUseCase:
    """Use case for retrieving user dashboard layout preferences."""

    def __init__(
        self,
        repository: UserDashboardPreferencesRepositoryInterface,
        unit_of_work: Any = None,
        logger_instance: Any = None,
    ):
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger_instance or logger

    async def execute(
        self,
        user_id: int,
        user_type: UserType,
    ) -> DashboardLayoutResponseDTO:
        """Get dashboard layout for a user.

        Args:
            user_id: ID of the user
            user_type: Type of user (admin or org_user)

        Returns:
            DashboardLayoutResponseDTO: User's dashboard layout
        """
        try:
            if self._unit_of_work:
                async with self._unit_of_work:
                    preferences = await self._repository.find_by_user(user_id, user_type)
                    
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
                        for pref in preferences
                    ]

                    # Sort by position
                    section_responses.sort(key=lambda x: x.position)

                    self._logger.info(
                        f"Dashboard layout retrieved for user {user_id} ({user_type.value})",
                        extra={"user_id": user_id, "user_type": user_type.value, "sections_count": len(section_responses)},
                    )

                    return DashboardLayoutResponseDTO(
                        user_id=user_id,
                        user_type=user_type.value,
                        sections=section_responses,
                    )
            else:
                preferences = await self._repository.find_by_user(user_id, user_type)
                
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
                    for pref in preferences
                ]

                # Sort by position
                section_responses.sort(key=lambda x: x.position)

                self._logger.info(
                    f"Dashboard layout retrieved for user {user_id} ({user_type.value})",
                    extra={"user_id": user_id, "user_type": user_type.value, "sections_count": len(section_responses)},
                )

                return DashboardLayoutResponseDTO(
                    user_id=user_id,
                    user_type=user_type.value,
                    sections=section_responses,
                )

        except Exception as e:
            self._logger.error(
                f"Error retrieving dashboard layout: {str(e)}",
                extra={"user_id": user_id, "user_type": user_type.value},
                exc_info=True,
            )
            # Return empty layout on error
            return DashboardLayoutResponseDTO(
                user_id=user_id,
                user_type=user_type.value,
                sections=[],
            )
