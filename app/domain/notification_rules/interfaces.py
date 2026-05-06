"""Notification Rules Domain Repository Interfaces."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any

from app.domain.notification_rules.entities import (
    NotificationRule,
    NotificationChannel,
    NotificationPriority,
)


class NotificationRuleReader(ABC):
    """Interface for reading notification rules."""

    @abstractmethod
    async def get_by_id(self, rule_id: int) -> Optional[NotificationRule]:
        """Get a notification rule by ID."""
        pass

    @abstractmethod
    async def get_by_name(self, name: str) -> Optional[NotificationRule]:
        """Get a notification rule by name."""
        pass

    @abstractmethod
    async def get_active_rules(self) -> List[NotificationRule]:
        """Get all active notification rules."""
        pass

    @abstractmethod
    async def get_rules_by_event_type(self, event_type: str) -> List[NotificationRule]:
        """Get rules that match a specific event type."""
        pass

    @abstractmethod
    async def get_rules_by_channel(self, channel: NotificationChannel) -> List[NotificationRule]:
        """Get rules for a specific notification channel."""
        pass


class NotificationRuleWriter(ABC):
    """Interface for writing notification rules."""

    @abstractmethod
    async def create(self, rule: NotificationRule) -> NotificationRule:
        """Create a new notification rule."""
        pass

    @abstractmethod
    async def update(self, rule: NotificationRule) -> NotificationRule:
        """Update an existing notification rule."""
        pass

    @abstractmethod
    async def delete(self, rule_id: int) -> bool:
        """Delete a notification rule by ID."""
        pass


class NotificationRuleValidator(ABC):
    """Interface for validating notification rules."""

    @abstractmethod
    async def exists_by_name(self, name: str) -> bool:
        """Check if a rule name exists."""
        pass

    @abstractmethod
    async def validate_name_uniqueness(self, name: str, exclude_id: Optional[int] = None) -> bool:
        """Validate that a rule name is unique."""
        pass

    @abstractmethod
    async def validate_template_exists(self, template_id: int) -> bool:
        """Validate that a notification template exists."""
        pass


class NotificationRuleRepository(
    NotificationRuleReader,
    NotificationRuleWriter,
    NotificationRuleValidator
):
    """Combined notification rule repository interface."""

    @abstractmethod
    async def list_all(
        self,
        page: int = 1,
        limit: int = 20,
        channel: Optional[NotificationChannel] = None,
        is_active: Optional[bool] = None,
        event_type: Optional[str] = None,
    ) -> tuple[List[NotificationRule], int]:
        """List all rules with pagination and filtering."""
        pass

    @abstractmethod
    async def test_rule(self, rule_id: int, sample_event: Dict[str, Any]) -> Dict[str, Any]:
        """Test a notification rule with sample event data."""
        pass

    @abstractmethod
    async def get_channels(self) -> List[NotificationChannel]:
        """Get all available notification channels."""
        pass

    @abstractmethod
    async def get_priorities(self) -> List[NotificationPriority]:
        """Get all available priority levels."""
        pass
