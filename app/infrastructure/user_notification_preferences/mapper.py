from app.domain.enums.user_type import UserType
from app.domain.user_notification_preferences.entities import UserNotificationPreferences
from app.infrastructure.db.models.user_notification_preferences import UserNotificationPreferencesModel


class UserNotificationPreferencesMapper:
    """Mapper for UserNotificationPreferences entity and model."""

    @staticmethod
    def to_domain(model: UserNotificationPreferencesModel) -> UserNotificationPreferences:
        """Convert model to domain entity."""
        return UserNotificationPreferences(
            id=model.id,
            user_id=model.user_id,
            user_type=UserType.from_string(model.user_type),
            send_to_dashboard=model.send_to_dashboard,
            send_to_email=model.send_to_email,
            denial_trend_enabled=model.denial_trend_enabled,
            cash_flow_enabled=model.cash_flow_enabled,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def to_model(entity: UserNotificationPreferences) -> UserNotificationPreferencesModel:
        """Convert domain entity to model."""
        return UserNotificationPreferencesModel(
            id=entity.id,
            user_id=entity.user_id,
            user_type=entity.user_type.value,
            send_to_dashboard=entity.send_to_dashboard,
            send_to_email=entity.send_to_email,
            denial_trend_enabled=entity.denial_trend_enabled,
            cash_flow_enabled=entity.cash_flow_enabled,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )

    @staticmethod
    def update_model(
        model: UserNotificationPreferencesModel, entity: UserNotificationPreferences
    ) -> UserNotificationPreferencesModel:
        """Update model from domain entity."""
        model.user_id = entity.user_id
        model.user_type = entity.user_type.value
        model.send_to_dashboard = entity.send_to_dashboard
        model.send_to_email = entity.send_to_email
        model.denial_trend_enabled = entity.denial_trend_enabled
        model.cash_flow_enabled = entity.cash_flow_enabled
        model.updated_at = entity.updated_at
        return model
