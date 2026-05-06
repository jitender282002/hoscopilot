"""Escalation Rules Infrastructure Mappers."""

from __future__ import annotations

from app.domain.enums.notification import NotificationTypeEnum
from app.domain.escalation_rules.entities import (
    EscalationRule,
    EscalationStatus,
    RuleName,
    NotificationRuleId,
    EscalationLevel,
    EscalationTrigger,
)
from app.infrastructure.db.models.escalation_rule import EscalationRuleModel


class EscalationRuleMapper:
    """Mapper between domain entity and database model."""

    @staticmethod
    def to_domain(model: EscalationRuleModel) -> EscalationRule:
        """Convert database model to domain entity."""
        # Map status
        try:
            status = EscalationStatus(
                model.notification_rule.status if hasattr(model, "status") else "active"
            )
        except (AttributeError, ValueError):
            status = EscalationStatus.ACTIVE

        # Convert channels from enum to string
        channels = [channel.value for channel in model.channels]

        return EscalationRule(
            name=RuleName(f"Level {model.level} - Rule {model.notification_rule_id}"),
            notification_rule_id=NotificationRuleId(model.notification_rule_id),
            level=EscalationLevel(model.level),
            trigger=EscalationTrigger.TIMEOUT,  # Default trigger
            timeout_minutes=model.timeout_minutes,
            channels=channels,
            recipient_roles=model.recipient_roles or [],
            recipient_users=model.recipient_users or [],
            status=status,
            conditions={},  # No conditions in model
            description=f"Escalation level {model.level} for notification rule {model.notification_rule_id}",
            id=model.id,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def to_model(entity: EscalationRule) -> EscalationRuleModel:
        """Convert domain entity to database model."""
        # Convert channels from string to enum
        try:
            channel_enums = [
                NotificationTypeEnum(channel) for channel in entity.channels
            ]
        except ValueError:
            channel_enums = [NotificationTypeEnum.EMAIL]  # Default

        return EscalationRuleModel(
            notification_rule_id=entity.notification_rule_id,
            level=entity.level,
            timeout_minutes=entity.timeout_minutes,
            channels=channel_enums,
            recipient_roles=entity.recipient_roles,
            recipient_users=entity.recipient_users,
            created_by=None,  # Will be set by repository
        )
