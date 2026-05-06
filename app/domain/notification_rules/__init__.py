"""Notification Rules Domain Module."""

from .entities import (
    NotificationRule,
    RuleName,
    EventType,
    NotificationChannel,
    NotificationPriority,
)
from .exceptions import (
    NotificationRuleNotFoundError,
    NotificationRuleAlreadyExistsError,
    InvalidNotificationRuleError,
    NotificationTemplateNotFoundError,
    NotificationRuleTestFailedError,
)
from .interfaces import NotificationRuleRepository

__all__ = [
    "NotificationRule",
    "RuleName",
    "EventType",
    "NotificationChannel",
    "NotificationPriority",
    "NotificationRuleRepository",
    "NotificationRuleNotFoundError",
    "NotificationRuleAlreadyExistsError",
    "InvalidNotificationRuleError",
    "NotificationTemplateNotFoundError",
    "NotificationRuleTestFailedError",
]
