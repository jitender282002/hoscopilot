"""System Settings Domain Module."""

from .entities import (
    SystemSetting,
    SettingKey,
    SettingValue,
    SettingType,
    SettingCategory,
)
from .exceptions import (
    SystemSettingNotFoundError,
    SystemSettingAlreadyExistsError,
    SystemSettingNotEditableError,
    InvalidSettingValueError,
    SystemSettingAccessDeniedError,
    BulkUpdateSystemSettingError,
)
from .interfaces import SystemSettingRepository

__all__ = [
    "SystemSetting",
    "SettingKey",
    "SettingValue",
    "SettingType",
    "SettingCategory",
    "SystemSettingRepository",
    "SystemSettingNotFoundError",
    "SystemSettingAlreadyExistsError",
    "SystemSettingNotEditableError",
    "InvalidSettingValueError",
    "SystemSettingAccessDeniedError",
    "BulkUpdateSystemSettingError",
]
