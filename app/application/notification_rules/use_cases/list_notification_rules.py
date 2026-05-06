"""List Notification Rules Use Case."""

from __future__ import annotations

from typing import Optional

from app.application.notification_rules.dto.response import (
    NotificationRuleListResponseDTO,
    NotificationRuleResponseDTO,
)
from app.domain.notification_rules.entities import NotificationChannel
from app.domain.notification_rules.interfaces import NotificationRuleRepository


class ListNotificationRulesUseCase:
    """Use case for listing notification rules with pagination and filtering."""

    def __init__(self, repository: NotificationRuleRepository):
        self._repository = repository

    async def execute(
        self,
        page: int = 1,
        limit: int = 20,
        channel: Optional[NotificationChannel] = None,
        is_active: Optional[bool] = None,
        event_type: Optional[str] = None,
    ) -> NotificationRuleListResponseDTO:
        """
        List notification rules with pagination and filtering.

        Args:
            page: Page number (default: 1)
            limit: Items per page (default: 20)
            channel: Filter by notification channel
            is_active: Filter by active status
            event_type: Filter by event type

        Returns:
            NotificationRuleListResponseDTO with rules and pagination info
        """
        rules, total = await self._repository.list_all(
            page=page,
            limit=limit,
            channel=channel,
            is_active=is_active,
            event_type=event_type
        )

        rule_dtos = [
            NotificationRuleResponseDTO.model_validate(rule.to_dict())
            for rule in rules
        ]

        return NotificationRuleListResponseDTO(
            rules=rule_dtos,
            total=total,
            page=page,
            limit=limit
        )
