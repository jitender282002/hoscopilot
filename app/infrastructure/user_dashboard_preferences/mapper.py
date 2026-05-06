from __future__ import annotations

from app.domain.user_dashboard_preferences.entities import UserDashboardPreferences
from app.domain.enums.user_type import UserType
from app.infrastructure.db.models.user_dashboard_preferences import UserDashboardPreferencesModel


class UserDashboardPreferencesMapper:
    """Mapper between domain entities and database models."""

    @staticmethod
    def to_domain(model: UserDashboardPreferencesModel) -> UserDashboardPreferences:
        """Convert database model to domain entity."""
        return UserDashboardPreferences(
            id=model.id,
            user_id=model.user_id,
            user_type=UserType.from_string(model.user_type),
            section_id=model.section_id,
            position=model.position,
            is_visible=model.is_visible,
            width=model.width,
            height=model.height,
            configuration=model.configuration or {},
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def to_model(entity: UserDashboardPreferences) -> UserDashboardPreferencesModel:
        """Convert domain entity to database model."""
        return UserDashboardPreferencesModel(
            id=entity.id,
            user_id=entity.user_id,
            user_type=entity.user_type.value,
            section_id=entity.section_id,
            position=entity.position,
            is_visible=entity.is_visible,
            width=entity.width,
            height=entity.height,
            configuration=entity.configuration or {},
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )

    @staticmethod
    def update_model(
        model: UserDashboardPreferencesModel, entity: UserDashboardPreferences
    ) -> UserDashboardPreferencesModel:
        """Update database model with domain entity values."""
        model.user_id = entity.user_id
        model.user_type = entity.user_type.value
        model.section_id = entity.section_id
        model.position = entity.position
        model.is_visible = entity.is_visible
        model.width = entity.width
        model.height = entity.height
        model.configuration = entity.configuration or {}
        model.updated_at = entity.updated_at
        return model
