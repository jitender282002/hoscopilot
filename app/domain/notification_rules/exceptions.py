"""Notification Rules Domain Exceptions."""

from __future__ import annotations

from app.core.exceptions import AppException


class NotificationRuleNotFoundError(AppException):
    """Raised when a notification rule is not found."""

    def __init__(self, rule_id: int):
        self.rule_id = rule_id
        super().__init__(
            status_code=404,
            detail=f"Notification rule not found: {rule_id}",
            code="NOTIFICATION_RULE_NOT_FOUND"
        )


class NotificationRuleAlreadyExistsError(AppException):
    """Raised when trying to create a rule that already exists."""

    def __init__(self, name: str):
        self.name = name
        super().__init__(
            status_code=409,
            detail=f"Notification rule already exists: {name}",
            code="NOTIFICATION_RULE_ALREADY_EXISTS"
        )


class InvalidNotificationRuleError(AppException):
    """Raised when notification rule data is invalid."""

    def __init__(self, message: str):
        super().__init__(
            status_code=400,
            detail=f"Invalid notification rule: {message}",
            code="INVALID_NOTIFICATION_RULE"
        )


class NotificationTemplateNotFoundError(AppException):
    """Raised when a notification template is not found."""

    def __init__(self, template_id: int):
        self.template_id = template_id
        super().__init__(
            status_code=404,
            detail=f"Notification template not found: {template_id}",
            code="NOTIFICATION_TEMPLATE_NOT_FOUND"
        )


class NotificationRuleTestFailedError(AppException):
    """Raised when notification rule test fails."""

    def __init__(self, rule_id: int, reason: str):
        self.rule_id = rule_id
        self.reason = reason
        super().__init__(
            status_code=400,
            detail=f"Notification rule test failed for rule {rule_id}: {reason}",
            code="NOTIFICATION_RULE_TEST_FAILED"
        )
