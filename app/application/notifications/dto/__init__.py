"""DTOs for Notifications module."""

from .request import (
    CreateNotificationDTO,
    UpdateNotificationDTO,
    GetNotificationDTO,
    ListNotificationsDTO,
    DeleteNotificationDTO,
    SendNotificationDTO,
    MarkNotificationAsReadDTO,
)

from .response import (
    NotificationResponseDTO,
    NotificationListResponseDTO,
    CreateNotificationResponseDTO,
    UpdateNotificationResponseDTO,
    DeleteNotificationResponseDTO,
    SendNotificationResponseDTO,
    MarkNotificationAsReadResponseDTO,
    NotificationStatsResponseDTO,
)

__all__ = [
    # Request DTOs
    "CreateNotificationDTO",
    "UpdateNotificationDTO",
    "GetNotificationDTO",
    "ListNotificationsDTO",
    "DeleteNotificationDTO",
    "SendNotificationDTO",
    "MarkNotificationAsReadDTO",
    # Response DTOs
    "NotificationResponseDTO",
    "NotificationListResponseDTO",
    "CreateNotificationResponseDTO",
    "UpdateNotificationResponseDTO",
    "DeleteNotificationResponseDTO",
    "SendNotificationResponseDTO",
    "MarkNotificationAsReadResponseDTO",
    "NotificationStatsResponseDTO",
]
