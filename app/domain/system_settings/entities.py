"""System Settings Domain Entities."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional

from app.domain.shared.value_objects.base import ValueObject
from app.domain.system_settings.exceptions import (
    InvalidSystemSettingError,
    SystemSettingNotEditableError,
)


class SettingType(str, Enum):
    STRING = "string"
    INTEGER = "integer"
    BOOLEAN = "boolean"
    JSON = "json"
    FLOAT = "float"


class SettingCategory(str, Enum):
    GENERAL = "general"
    SECURITY = "security"
    NOTIFICATION = "notification"
    INTEGRATION = "integration"
    PERFORMANCE = "performance"
    FEATURE_FLAGS = "feature_flags"


class SettingKey(ValueObject[str]):
    """System setting key value object."""

    def __init__(self, value: str):
        if not value or not isinstance(value, str):
            raise InvalidSystemSettingError("Setting key must be a non-empty string")
        if len(value) > 100:
            raise InvalidSystemSettingError(
                "Setting key must be 100 characters or less"
            )
        super().__init__(value)


class SettingValue(ValueObject[Any]):
    """System setting value value object."""

    def __init__(self, value: Any, setting_type: SettingType):
        # Validate before calling super().__init__
        self._validate_value_for_type(value, setting_type)
        # Store both value and type as a tuple to maintain immutability
        object.__setattr__(self, "value", (value, setting_type))

    @property
    def actual_value(self) -> Any:
        """Get the actual value."""
        return self.value[0]

    @property
    def setting_type(self) -> SettingType:
        """Get the setting type."""
        return self.value[1]

    def _validate_value_for_type(self, value: Any, setting_type: SettingType) -> None:
        """Validate value against setting type."""
        if setting_type == SettingType.STRING and not isinstance(value, str):
            raise InvalidSystemSettingError("String setting must be a string")
        elif setting_type == SettingType.INTEGER and not isinstance(value, int):
            raise InvalidSystemSettingError("Integer setting must be an integer")
        elif setting_type == SettingType.BOOLEAN and not isinstance(value, bool):
            raise InvalidSystemSettingError("Boolean setting must be a boolean")
        elif setting_type == SettingType.FLOAT and not isinstance(value, (int, float)):
            raise InvalidSystemSettingError("Float setting must be a number")
        elif setting_type == SettingType.JSON and not isinstance(value, (dict, list)):
            raise InvalidSystemSettingError("JSON setting must be a dict or list")


class SystemSetting:
    """System setting entity."""

    def __init__(
        self,
        key: SettingKey,
        value: SettingValue,
        default_value: SettingValue,
        category: SettingCategory,
        description: str,
        is_public: bool = False,
        is_editable: bool = True,
        id: Optional[int] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
        updated_by: Optional[int] = None,
    ):
        self.id = id
        self._key = key
        self._value = value
        self._default_value = default_value
        self._category = category
        self._description = description
        self._is_public = is_public
        self._is_editable = is_editable
        self.created_at = created_at or datetime.now(timezone.utc)
        self.updated_at = updated_at or datetime.now(timezone.utc)
        self.updated_by = updated_by

    @property
    def key(self) -> str:
        return self._key.value

    @property
    def value(self) -> Any:
        return self._value.actual_value

    @property
    def default_value(self) -> Any:
        return self._default_value.actual_value

    @property
    def setting_type(self) -> SettingType:
        return self._value.setting_type

    @property
    def category(self) -> SettingCategory:
        return self._category

    @property
    def description(self) -> str:
        return self._description

    @property
    def is_public(self) -> bool:
        return self._is_public

    @property
    def is_editable(self) -> bool:
        return self._is_editable

    def update_value(self, new_value: Any, updated_by: Optional[int] = None) -> None:
        """Update the setting value."""
        if not self._is_editable:
            raise SystemSettingNotEditableError(self.key)

        # Create new SettingValue to validate
        validated_value = SettingValue(new_value, self.setting_type)
        self._value = validated_value
        self.updated_at = datetime.now(timezone.utc)
        self.updated_by = updated_by

    def reset_to_default(self, updated_by: Optional[int] = None) -> None:
        """Reset setting to default value."""
        if not self._is_editable:
            raise SystemSettingNotEditableError(self.key)

        self._value = self._default_value
        self.updated_at = datetime.now(timezone.utc)
        self.updated_by = updated_by

    def to_dict(self) -> Dict[str, Any]:
        """Convert setting to dictionary representation."""
        return {
            "id": self.id,
            "key": self.key,
            "value": self.value,
            "default_value": self.default_value,
            "type": self.setting_type.value,
            "category": self.category.value,
            "description": self.description,
            "is_public": self.is_public,
            "is_editable": self.is_editable,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "updated_by": self.updated_by,
        }
