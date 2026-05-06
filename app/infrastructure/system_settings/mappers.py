"""System Settings Infrastructure Mappers."""

from __future__ import annotations

from typing import Any

from app.domain.system_settings.entities import (
    SystemSetting,
    SettingKey,
    SettingValue,
    SettingType,
    SettingCategory,
)
from app.infrastructure.db.models.system_setting import SystemSettingModel


class SystemSettingMapper:
    """Mapper between domain entity and database model."""

    @staticmethod
    def to_domain(model: SystemSettingModel) -> SystemSetting:
        """Convert database model to domain entity."""
        # Infer setting type from value
        value = model.value
        setting_type = SystemSettingMapper._infer_type(value)

        return SystemSetting(
            key=SettingKey(model.key),
            value=SettingValue(value, setting_type),
            default_value=SettingValue(value, setting_type),  # No default in model
            category=SettingCategory.GENERAL,  # No category in model
            description=model.description or "",
            is_public=True,  # No visibility in model
            is_editable=True,  # No editability in model
            id=None,  # No ID in model (key is primary)
            created_at=getattr(model, 'created_at', None),
            updated_at=getattr(model, 'updated_at', None),
            updated_by=None,  # No updated_by in model
        )

    @staticmethod
    def to_model(entity: SystemSetting) -> SystemSettingModel:
        """Convert domain entity to database model."""
        return SystemSettingModel(
            key=entity.key,
            value=entity.value if isinstance(entity.value, dict) else {"value": entity.value},
            description=entity.description,
        )

    @staticmethod
    def _infer_type(value: Any) -> SettingType:
        """Infer setting type from value."""
        if value is None:
            return SettingType.STRING
        elif isinstance(value, bool):
            return SettingType.BOOLEAN
        elif isinstance(value, int):
            return SettingType.INTEGER
        elif isinstance(value, float):
            return SettingType.FLOAT
        elif isinstance(value, (dict, list)):
            return SettingType.JSON
        else:
            return SettingType.STRING
