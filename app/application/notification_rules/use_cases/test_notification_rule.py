"""Test Notification Rule Use Case."""

from __future__ import annotations

from app.application.notification_rules.dto.response import (
    TestNotificationRuleResponseDTO,
    NotificationRuleTestRequestDTO,
)
from app.domain.notification_rules.exceptions import (
    NotificationRuleNotFoundError,
    NotificationRuleTestFailedError,
)
from app.domain.notification_rules.interfaces import NotificationRuleRepository


class TestNotificationRuleUseCase:
    """Use case for testing notification rules with sample data."""

    def __init__(self, repository: NotificationRuleRepository):
        self._repository = repository

    async def execute(
        self,
        rule_id: int,
        dto: NotificationRuleTestRequestDTO
    ) -> TestNotificationRuleResponseDTO:
        """
        Test a notification rule with sample event data.

        Args:
            rule_id: The rule ID to test
            dto: Test request DTO with sample event data

        Returns:
            TestNotificationRuleResponseDTO

        Raises:
            NotificationRuleNotFoundError: If rule not found
            NotificationRuleTestFailedError: If test fails
        """
        try:
            test_result = await self._repository.test_rule(rule_id, dto.sample_event)

            return TestNotificationRuleResponseDTO(
                rule_id=test_result["rule_id"],
                rule_name=test_result["rule_name"],
                matches=test_result["matches"],
                event_type=test_result["event_type"],
                channel=test_result["channel"],
                priority=test_result["priority"],
                conditions=test_result["conditions"],
                sample_event=test_result["sample_event"],
            )

        except NotificationRuleNotFoundError:
            raise
        except Exception as e:
            raise NotificationRuleTestFailedError(rule_id, str(e)) from e
