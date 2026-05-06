"""Get Notification Rule Use Case."""

from __future__ import annotations

from app.application.notification_rules.dto.response import NotificationRuleResponseDTO
from app.domain.notification_rules.exceptions import NotificationRuleNotFoundError
from app.domain.notification_rules.interfaces import NotificationRuleRepository


class GetNotificationRuleUseCase:
    """Use case for getting a specific notification rule."""

    def __init__(self, repository: NotificationRuleRepository):
        self._repository = repository

    async def execute(self, rule_id: int) -> NotificationRuleResponseDTO:
        """
        Get a specific notification rule by ID.

        Args:
            rule_id: The rule ID

        Returns:
            NotificationRuleResponseDTO

        Raises:
            NotificationRuleNotFoundError: If rule not found
        """
        rule = await self._repository.get_by_id(rule_id)
        if not rule:
            raise NotificationRuleNotFoundError(rule_id)

        return NotificationRuleResponseDTO.model_validate(rule.to_dict())
