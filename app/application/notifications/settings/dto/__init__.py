"""DTOs for Notification Settings module."""

from .request import (
    CreateNotificationSettingsDTO,
    UpdateNotificationSettingsDTO,
    GetNotificationSettingsDTO,
    ListNotificationSettingsDTO,
    DeleteNotificationSettingsDTO,
    TestNotificationSettingsDTO,
)

from .response import (
    NotificationSettingsResponseDTO,
    NotificationSettingsListResponseDTO,
    CreateNotificationSettingsResponseDTO,
    UpdateNotificationSettingsResponseDTO,
    DeleteNotificationSettingsResponseDTO,
    TestNotificationSettingsResponseDTO,
    NotificationSettingsStatsResponseDTO,
)

__all__ = [
    # Request DTOs
    "CreateNotificationSettingsDTO",
    "UpdateNotificationSettingsDTO",
    "GetNotificationSettingsDTO",
    "ListNotificationSettingsDTO",
    "DeleteNotificationSettingsDTO",
    "TestNotificationSettingsDTO",
    # Response DTOs
    "NotificationSettingsResponseDTO",
    "NotificationSettingsListResponseDTO",
    "CreateNotificationSettingsResponseDTO",
    "UpdateNotificationSettingsResponseDTO",
    "DeleteNotificationSettingsResponseDTO",
    "TestNotificationSettingsResponseDTO",
    "NotificationSettingsStatsResponseDTO",
]
