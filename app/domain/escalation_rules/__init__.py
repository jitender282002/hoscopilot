"""Escalation Rules Domain Module."""

from .entities import (
    EscalationRule,
)
from .exceptions import (
    EscalationRuleNotFoundError,
    EscalationRuleAlreadyExistsError,
    InvalidEscalationRuleError,
    NotificationRuleNotFoundError,
    EscalationLevelConflictError,
    EscalationTriggerFailedError,
    EscalationTimeoutError,
)
from .interfaces import EscalationRulesRepositoryInterface

__all__ = [
    "EscalationRule",
    "EscalationRulesRepositoryInterface",
    "EscalationRuleNotFoundError",
    "EscalationRuleAlreadyExistsError",
    "InvalidEscalationRuleError",
    "NotificationRuleNotFoundError",
    "EscalationLevelConflictError",
    "EscalationTriggerFailedError",
    "EscalationTimeoutError",
]
