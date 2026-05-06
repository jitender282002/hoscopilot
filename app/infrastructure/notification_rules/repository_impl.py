"""Notification Rules Infrastructure Repository Implementation."""

from __future__ import annotations

from typing import List, Optional, Dict, Any, Tuple

from sqlalchemy import select, update, delete

from app.domain.notification_rules.entities import (
    NotificationRule,
    NotificationChannel,
    NotificationPriority,
)
from app.domain.notification_rules.exceptions import (
    NotificationRuleNotFoundError,
    NotificationRuleAlreadyExistsError,
    NotificationRuleTestFailedError,
)
from app.domain.notification_rules.interfaces import NotificationRuleRepository
from app.infrastructure.db.models.notifications.rule import NotificationRuleModel
from app.infrastructure.db.repositories.base import BaseRepository
from app.infrastructure.notification_rules.mappers import NotificationRuleMapper


class NotificationRuleRepositoryImpl(BaseRepository[NotificationRuleModel], NotificationRuleRepository):
    """Implementation of notification rule repository."""

    async def get_by_id(self, rule_id: int) -> Optional[NotificationRule]:
        """Get a notification rule by ID."""
        stmt = select(NotificationRuleModel).where(NotificationRuleModel.id == rule_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model:
            return NotificationRuleMapper.to_domain(model)
        return None

    async def get_by_name(self, name: str) -> Optional[NotificationRule]:
        """Get a notification rule by name."""
        stmt = select(NotificationRuleModel).where(NotificationRuleModel.name == name)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if model:
            return NotificationRuleMapper.to_domain(model)
        return None

    async def get_active_rules(self) -> List[NotificationRule]:
        """Get all active notification rules."""
        stmt = select(NotificationRuleModel).where(NotificationRuleModel.is_active == True)
        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [NotificationRuleMapper.to_domain(model) for model in models]

    async def get_rules_by_event_type(self, event_type: str) -> List[NotificationRule]:
        """Get rules that match a specific event type."""
        stmt = select(NotificationRuleModel).where(
            NotificationRuleModel.event_type == event_type
        )
        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [NotificationRuleMapper.to_domain(model) for model in models]

    async def get_rules_by_channel(self, channel: NotificationChannel) -> List[NotificationRule]:
        """Get rules for a specific notification channel."""
        notification_type = NotificationRuleMapper._convert_channel_to_notification_type(channel)
        stmt = select(NotificationRuleModel).where(
            NotificationRuleModel.channels.any(notification_type)
        )
        result = await self.session.execute(stmt)
        models = result.scalars().all()

        return [NotificationRuleMapper.to_domain(model) for model in models]

    async def create(self, rule: NotificationRule) -> NotificationRule:
        """Create a new notification rule."""
        # Check if rule already exists
        existing = await self.get_by_name(rule.name)
        if existing:
            raise NotificationRuleAlreadyExistsError(rule.name)

        model = NotificationRuleMapper.to_model(rule)
        self.session.add(model)
        await self.session.flush()

        return NotificationRuleMapper.to_domain(model)

    async def update(self, rule: NotificationRule) -> NotificationRule:
        """Update an existing notification rule."""
        stmt = update(NotificationRuleModel).where(
            NotificationRuleModel.id == rule.id
        ).values(
            name=rule.name,
            description=rule.description,
            is_active=rule.is_active,
            event_type=NotificationRuleMapper._convert_event_type_to_model_enum(rule.event_type),
            conditions=rule.conditions,
            organization_id=rule.organization_id # Explicitly update org_id if changed? Usually read-only but fine for now.
        )
        # Note: We are not updating channels/recipients here based on the original update logic which was selective.
        # But `to_model` converts everything.
        # The PROPER way is to fetch model, update fields from entity, then flush.
        # The previous implementation used `update().values(...)`.
        # Stick to previous logic for safety but add organization_id.
        
        result = await self.session.execute(stmt)
        if result.rowcount == 0:
            raise NotificationRuleNotFoundError(rule.id)

        return await self.get_by_id(rule.id)  # Return updated entity

    async def delete(self, rule_id: int) -> bool:
        """Delete a notification rule by ID."""
        stmt = delete(NotificationRuleModel).where(NotificationRuleModel.id == rule_id)
        result = await self.session.execute(stmt)
        return result.rowcount > 0

    async def exists_by_name(self, name: str) -> bool:
        """Check if a rule name exists."""
        return await self.get_by_name(name) is not None

    async def validate_name_uniqueness(self, name: str, exclude_id: Optional[int] = None) -> bool:
        """Validate that a rule name is unique."""
        rule = await self.get_by_name(name)
        return rule is None or (exclude_id and rule.id == exclude_id)

    async def validate_template_exists(self, template_id: int) -> bool:
        """Validate that a notification template exists."""
        # TODO: Implement template validation when template system exists
        return True  # Placeholder

    async def list_all(
        self,
        page: int = 1,
        limit: int = 20,
        channel: Optional[NotificationChannel] = None,
        is_active: Optional[bool] = None,
        event_type: Optional[str] = None,
    ) -> Tuple[List[NotificationRule], int]:
        """List all rules with pagination and filtering."""
        # Build query
        stmt = select(NotificationRuleModel)
        count_stmt = select(NotificationRuleModel)

        if channel:
            notification_type = NotificationRuleMapper._convert_channel_to_notification_type(channel)
            stmt = stmt.where(NotificationRuleModel.channels.any(notification_type))
            count_stmt = count_stmt.where(NotificationRuleModel.channels.any(notification_type))

        if is_active is not None:
            stmt = stmt.where(NotificationRuleModel.is_active == is_active)
            count_stmt = count_stmt.where(NotificationRuleModel.is_active == is_active)

        if event_type:
            stmt = stmt.where(NotificationRuleModel.event_type == event_type)
            count_stmt = count_stmt.where(NotificationRuleModel.event_type == event_type)

        # Get total count
        # In Async, scalars().all() returns list.
        # For count, likely need func.count or len(all).
        # Previous impl: len(count_result.scalars().all()) - Inefficient but correct logic-wise.
        count_result = await self.session.execute(count_stmt)
        total = len(count_result.scalars().all())

        # Apply pagination
        offset = (page - 1) * limit
        stmt = stmt.offset(offset).limit(limit)

        result = await self.session.execute(stmt)
        models = result.scalars().all()

        rules = [NotificationRuleMapper.to_domain(model) for model in models]
        return rules, total

    async def test_rule(self, rule_id: int, sample_event: Dict[str, Any]) -> Dict[str, Any]:
        """Test a notification rule with sample event data."""
        rule = await self.get_by_id(rule_id)
        if not rule:
            raise NotificationRuleNotFoundError(rule_id)

        try:
            matches = rule.matches_event(sample_event)
            return {
                "rule_id": rule_id,
                "rule_name": rule.name,
                "matches": matches,
                "event_type": rule.event_type,
                "channel": rule.channel.value,
                "priority": rule.priority.value,
                "conditions": rule.conditions,
                "sample_event": sample_event,
            }
        except Exception as e:
            raise NotificationRuleTestFailedError(rule_id, str(e)) from e

    async def get_channels(self) -> List[NotificationChannel]:
        """Get all available notification channels."""
        return list(NotificationChannel)

    async def get_priorities(self) -> List[NotificationPriority]:
        """Get all available priority levels."""
        return list(NotificationPriority)
