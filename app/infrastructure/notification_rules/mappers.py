"""Notification Rules Infrastructure Mappers."""

from __future__ import annotations

from app.domain.enums.notification import (
    NotificationTypeEnum,
    NotificationSeverityEnum,
)
from app.domain.notification_rules.entities import (
    NotificationRule,
    RuleName,
    EventType,
    NotificationChannel,
    NotificationPriority,
)
from app.infrastructure.db.models.notifications.rule import NotificationRuleModel


class NotificationRuleMapper:
    """Mapper between domain entity and database model."""

    @staticmethod
    def to_domain(model: NotificationRuleModel) -> NotificationRule:
        """Convert database model to domain entity."""
        # Convert model channels to domain channel (take first for simplicity)
        channel = NotificationRuleMapper._convert_notification_type_to_channel(
            model.channels[0] if model.channels else NotificationTypeEnum.EMAIL
        )

        # Convert severity to priority (map first severity to priority)
        priority = NotificationRuleMapper._convert_severity_to_priority(
            model.severity_levels[0] if model.severity_levels else NotificationSeverityEnum.INFO
        )

        # Build conditions from model fields
        conditions = model.conditions or {}
        if model.severity_levels:
            conditions["severity_levels"] = [s.value for s in model.severity_levels]
        if model.target_types:
            conditions["target_types"] = [t.value for t in model.target_types]
        if model.recipient_roles:
            conditions["recipient_roles"] = model.recipient_roles
        if model.recipient_users:
            conditions["recipient_users"] = model.recipient_users

        return NotificationRule(
            name=RuleName(model.name),
            event_type=EventType(model.event_type.value),
            channel=channel,
            priority=priority,
            conditions=conditions,
            organization_id=int(model.organization_id),
            template_id=None,  # No template_id in model
            description=model.description,
            is_active=model.is_active,
            id=model.id,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def to_model(entity: NotificationRule) -> NotificationRuleModel:
        """Convert domain entity to database model."""
        # Convert domain channel back to notification type
        notification_type = NotificationRuleMapper._convert_channel_to_notification_type(
            entity.channel
        )

        # Convert domain priority back to severity
        severity = NotificationRuleMapper._convert_priority_to_severity(
            entity.priority
        )

        # Extract conditions back to model fields
        conditions = entity.conditions.copy()
        severity_levels = conditions.pop("severity_levels", [severity.value])
        target_types = conditions.pop("target_types", [])
        recipient_roles = conditions.pop("recipient_roles", [])
        recipient_users = conditions.pop("recipient_users", [])

        return NotificationRuleModel(
            name=entity.name,
            organization_id=str(entity.organization_id),
            description=entity.description,
            is_active=entity.is_active,
            event_type=NotificationRuleMapper._convert_event_type_to_model_enum(entity.event_type),
            severity_levels=[NotificationSeverityEnum(s) for s in severity_levels],
            target_types=[NotificationRuleMapper._convert_target_type_to_model_enum(t) for t in target_types],
            channels=[notification_type],
            conditions=conditions,
            recipient_roles=recipient_roles,
            recipient_users=recipient_users,
            escalation_enabled=False,  # Default values
            escalation_timeout_minutes=60,
            max_escalation_levels=3,
        )

    @staticmethod
    def _convert_notification_type_to_channel(notification_type: NotificationTypeEnum) -> NotificationChannel:
        """Convert notification type enum to notification channel enum."""
        mapping = {
            NotificationTypeEnum.EMAIL: NotificationChannel.EMAIL,
            NotificationTypeEnum.SMS: NotificationChannel.SMS,
            NotificationTypeEnum.PUSH: NotificationChannel.PUSH,
            NotificationTypeEnum.WEBHOOK: NotificationChannel.WEBHOOK,
            NotificationTypeEnum.IN_APP: NotificationChannel.IN_APP,
        }
        return mapping.get(notification_type, NotificationChannel.EMAIL)

    @staticmethod
    def _convert_channel_to_notification_type(channel: NotificationChannel) -> NotificationTypeEnum:
        """Convert notification channel enum to notification type enum."""
        mapping = {
            NotificationChannel.EMAIL: NotificationTypeEnum.EMAIL,
            NotificationChannel.SMS: NotificationTypeEnum.SMS,
            NotificationChannel.PUSH: NotificationTypeEnum.PUSH,
            NotificationChannel.WEBHOOK: NotificationTypeEnum.WEBHOOK,
            NotificationChannel.IN_APP: NotificationTypeEnum.IN_APP,
        }
        return mapping.get(channel, NotificationTypeEnum.EMAIL)

    @staticmethod
    def _convert_severity_to_priority(severity: NotificationSeverityEnum) -> NotificationPriority:
        """Convert severity enum to priority enum."""
        mapping = {
            NotificationSeverityEnum.INFO: NotificationPriority.LOW,
            NotificationSeverityEnum.WARNING: NotificationPriority.MEDIUM,
            NotificationSeverityEnum.ERROR: NotificationPriority.HIGH,
            NotificationSeverityEnum.CRITICAL: NotificationPriority.URGENT,
        }
        return mapping.get(severity, NotificationPriority.MEDIUM)

    @staticmethod
    def _convert_priority_to_severity(priority: NotificationPriority) -> NotificationSeverityEnum:
        """Convert priority enum to severity enum."""
        mapping = {
            NotificationPriority.LOW: NotificationSeverityEnum.INFO,
            NotificationPriority.MEDIUM: NotificationSeverityEnum.WARNING,
            NotificationPriority.HIGH: NotificationSeverityEnum.ERROR,
            NotificationPriority.URGENT: NotificationSeverityEnum.CRITICAL,
        }
        return mapping.get(priority, NotificationSeverityEnum.WARNING)

    @staticmethod
    def _convert_event_type_to_model_enum(event_type: str) -> NotificationEventTypeEnum:
        """Convert event type string to model enum."""
        try:
            return NotificationEventTypeEnum(event_type)
        except ValueError:
            return NotificationEventTypeEnum.USER_INVITED  # Default

    @staticmethod
    def _convert_target_type_to_model_enum(target_type: str) -> NotificationTargetTypeEnum:
        """Convert target type string to model enum."""
        try:
            return NotificationTargetTypeEnum(target_type)
        except ValueError:
            return NotificationTargetTypeEnum.ADMIN  # Default
