"""Create Escalation Condition Use Case."""
from typing import Any

from app.domain.escalation_rules.entities import EscalationCondition
from app.domain.escalation_rules.interfaces import (
    EscalationConditionRepositoryInterface,
)


class CreateEscalationConditionUseCase:
    """Use case for creating escalation conditions."""

    def __init__(
        self,
        escalation_condition_repository: EscalationConditionRepositoryInterface,
        unit_of_work: Any,
        logger: Any,
        audit_logger: Any,
    ):
        self._repository = escalation_condition_repository
        self.unit_of_work = unit_of_work
        self.logger = logger
        self.audit_logger = audit_logger

    async def execute(
        self, rule_id: str, field: str, operator: str, value: Any
    ) -> EscalationCondition:
        condition = EscalationCondition(
            rule_id=rule_id, field=field, operator=operator, value=value
        )

        async with self.unit_of_work:
            result = await self._repository.create_condition(condition)
            
            # Create domain event (Condition created is Rule updated)
            from app.domain.escalation_rules.events import event_rule_updated
            event = event_rule_updated(
                rule_id=str(rule_id),
                actor_id="system",
                old_data={},
                new_data={
                    "added_condition": str(result.id) if hasattr(result, "id") else "new",
                    "field": field,
                    "operator": operator,
                    "value": value
                }
            )
            self.unit_of_work.collect([event])

            await self.unit_of_work.commit()

            return result
