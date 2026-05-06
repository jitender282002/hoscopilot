"""Notification Rules Domain Entities."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Dict, Any, Optional

from app.domain.shared.value_objects.base import ValueObject


class NotificationChannel(str, Enum):
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    WEBHOOK = "webhook"
    IN_APP = "in_app"


class NotificationPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class RuleName(ValueObject[str]):
    """Notification rule name value object."""

    def __init__(self, value: str):
        if not value or not isinstance(value, str):
            raise ValueError("Rule name must be a non-empty string")
        if len(value) > 200:
            raise ValueError("Rule name must be 200 characters or less")
        super().__init__(value)


class EventType(ValueObject[str]):
    """Event type value object."""

    def __init__(self, value: str):
        if not value or not isinstance(value, str):
            raise ValueError("Event type must be a non-empty string")
        if len(value) > 100:
            raise ValueError("Event type must be 100 characters or less")
        super().__init__(value)


class NotificationRule:
    """Notification rule entity."""

    def __init__(
        self,
        name: RuleName,
        event_type: EventType,
        channel: NotificationChannel,
        priority: NotificationPriority,
        conditions: Dict[str, Any],
        organization_id: int,
        template_id: Optional[int] = None,
        description: Optional[str] = None,
        is_active: bool = True,
        id: Optional[int] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
    ):
        self.id = id
        self._organization_id = organization_id
        self._name = name
        self._event_type = event_type
        self._channel = channel
        self._priority = priority
        self._conditions = conditions
        self._template_id = template_id
        self._description = description
        self._is_active = is_active
        self.created_at = created_at or datetime.now(timezone.utc)
        self.updated_at = updated_at or datetime.now(timezone.utc)

    @property
    def organization_id(self) -> Optional[int]:
        return self._organization_id

    @property
    def name(self) -> str:
        return self._name.value

    @property
    def event_type(self) -> str:
        return self._event_type.value

    @property
    def channel(self) -> NotificationChannel:
        return self._channel

    @property
    def priority(self) -> NotificationPriority:
        return self._priority

    @property
    def conditions(self) -> Dict[str, Any]:
        return self._conditions

    @property
    def template_id(self) -> Optional[int]:
        return self._template_id

    @property
    def description(self) -> Optional[str]:
        return self._description

    @property
    def is_active(self) -> bool:
        return self._is_active

    def activate(self) -> None:
        """Activate the notification rule."""
        self._is_active = True
        self.updated_at = datetime.now(timezone.utc)

    def deactivate(self) -> None:
        """Deactivate the notification rule."""
        self._is_active = False
        self.updated_at = datetime.now(timezone.utc)

    def toggle(self) -> None:
        """Toggle the active status of the rule."""
        self._is_active = not self._is_active
        self.updated_at = datetime.now(timezone.utc)

    def update_conditions(self, conditions: Dict[str, Any]) -> None:
        """Update the rule conditions."""
        self._conditions = conditions
        self.updated_at = datetime.now(timezone.utc)

    def update_priority(self, priority: NotificationPriority) -> None:
        """Update the rule priority."""
        self._priority = priority
        self.updated_at = datetime.now(timezone.utc)

    def update_template(self, template_id: Optional[int]) -> None:
        """Update the template ID."""
        self._template_id = template_id
        self.updated_at = datetime.now(timezone.utc)

    def matches_event(self, event_data: Dict[str, Any]) -> bool:
        """Check if this rule matches the given event data."""
        if not self._is_active:
            return False

        # Basic event type matching
        if event_data.get("event_type") != self.event_type:
            return False

        # Check conditions
        for condition_key, condition_value in self._conditions.items():
            if event_data.get(condition_key) != condition_value:
                return False

        return True

    def to_dict(self) -> Dict[str, Any]:
        """Convert rule to dictionary representation."""
        return {
            "id": self.id,
            "name": self.name,
            "event_type": self.event_type,
            "channel": self.channel.value,
            "priority": self.priority.value,
            "conditions": self.conditions,
            "template_id": self.template_id,
            "description": self.description,
            "is_active": self.is_active,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }
