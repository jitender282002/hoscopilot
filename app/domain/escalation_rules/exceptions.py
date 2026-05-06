"""Escalation Rules Domain Exceptions."""

from __future__ import annotations

from app.core.exceptions import AppException


class EscalationRuleNotFoundError(AppException):
    """Raised when an escalation rule is not found."""

    def __init__(self, rule_id: int):
        self.rule_id = rule_id
        super().__init__(
            status_code=404,
            detail=f"Escalation rule not found: {rule_id}",
            code="ESCALATION_RULE_NOT_FOUND"
        )


class EscalationRuleAlreadyExistsError(AppException):
    """Raised when trying to create a rule that already exists."""

    def __init__(self, name: str):
        self.name = name
        super().__init__(
            status_code=409,
            detail=f"Escalation rule already exists: {name}",
            code="ESCALATION_RULE_ALREADY_EXISTS"
        )


class InvalidEscalationRuleError(AppException):
    """Raised when escalation rule data is invalid."""

    def __init__(self, message: str):
        super().__init__(
            status_code=400,
            detail=f"Invalid escalation rule: {message}",
            code="INVALID_ESCALATION_RULE"
        )


class NotificationRuleNotFoundError(AppException):
    """Raised when a notification rule is not found."""

    def __init__(self, notification_rule_id: int):
        self.notification_rule_id = notification_rule_id
        super().__init__(
            status_code=404,
            detail=f"Notification rule not found: {notification_rule_id}",
            code="NOTIFICATION_RULE_NOT_FOUND"
        )


class EscalationLevelConflictError(AppException):
    """Raised when escalation level conflicts with existing rule."""

    def __init__(self, notification_rule_id: int, level: int):
        self.notification_rule_id = notification_rule_id
        self.level = level
        super().__init__(
            status_code=409,
            detail=f"Escalation level {level} already exists for notification rule {notification_rule_id}",
            code="ESCALATION_LEVEL_CONFLICT"
        )


class EscalationTriggerFailedError(AppException):
    """Raised when escalation rule trigger fails."""

    def __init__(self, rule_id: int, reason: str):
        self.rule_id = rule_id
        self.reason = reason
        super().__init__(
            status_code=400,
            detail=f"Escalation trigger failed for rule {rule_id}: {reason}",
            code="ESCALATION_TRIGGER_FAILED"
        )


class EscalationTimeoutError(AppException):
    """Raised when escalation timeout occurs."""

    def __init__(self, rule_id: int, timeout_minutes: int):
        self.rule_id = rule_id
        self.timeout_minutes = timeout_minutes
        super().__init__(
            status_code=408,
            detail=f"Escalation timeout occurred for rule {rule_id} after {timeout_minutes} minutes",
            code="ESCALATION_TIMEOUT"
        )
