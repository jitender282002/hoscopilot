"""System Settings Domain Exceptions."""

from __future__ import annotations

from app.core.exceptions import AppException


class SystemSettingNotFoundError(AppException):
    """Raised when a system setting is not found."""

    def __init__(self, key: str):
        self.key = key
        super().__init__(
            status_code=404,
            detail=f"System setting not found: {key}",
            code="SYSTEM_SETTING_NOT_FOUND"
        )


class SystemSettingAlreadyExistsError(AppException):
    """Raised when trying to create a setting that already exists."""

    def __init__(self, key: str):
        self.key = key
        super().__init__(
            status_code=409,
            detail=f"System setting already exists: {key}",
            code="SYSTEM_SETTING_ALREADY_EXISTS"
        )


class InvalidSystemSettingError(AppException):
    """Raised when system setting data is invalid."""

    def __init__(self, message: str):
        super().__init__(
            status_code=400,
            detail=f"Invalid system setting: {message}",
            code="INVALID_SYSTEM_SETTING"
        )


class SystemSettingNotEditableError(AppException):
    """Raised when trying to modify a non-editable setting."""

    def __init__(self, key: str):
        self.key = key
        super().__init__(
            status_code=403,
            detail=f"System setting is not editable: {key}",
            code="SYSTEM_SETTING_NOT_EDITABLE"
        )


class InvalidSettingValueError(AppException):
    """Raised when setting value is invalid for its type."""

    def __init__(self, key: str, value: any, expected_type: str):
        self.key = key
        self.value = value
        self.expected_type = expected_type
        super().__init__(
            status_code=400,
            detail=f"Invalid value for setting {key}: expected {expected_type}",
            code="INVALID_SETTING_VALUE"
        )


class SystemSettingAccessDeniedError(AppException):
    """Raised when user doesn't have access to system setting operations."""

    def __init__(self, operation: str, key: str):
        self.operation = operation
        self.key = key
        super().__init__(
            status_code=403,
            detail=f"Access denied to {operation} system setting: {key}",
            code="SYSTEM_SETTING_ACCESS_DENIED"
        )


class BulkUpdateSystemSettingError(AppException):
    """Raised when bulk update of settings fails."""

    def __init__(self, failed_keys: list[str]):
        self.failed_keys = failed_keys
        super().__init__(
            status_code=400,
            detail=f"Bulk update failed for settings: {', '.join(failed_keys)}",
            code="BULK_UPDATE_SYSTEM_SETTING_ERROR"
        )
