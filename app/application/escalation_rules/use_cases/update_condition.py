"""Update Escalation Condition Use Case."""
from typing import Any

from app.domain.escalation_rules.entities import EscalationCondition
from app.domain.escalation_rules.interfaces import (
    EscalationConditionRepositoryInterface,
)


class UpdateEscalationConditionUseCase:
    """Use case for updating escalation conditions."""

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

    async def execute(self, condition_id: str, field: str, operator: str, value: Any) -> EscalationCondition:
        async with self.unit_of_work:
            result = await self._repository.update_condition(condition_id, field, operator, value)
            
            # Create domain event
            from app.domain.escalation_rules.events import event_rule_updated
            event = event_rule_updated(
                rule_id=str(result.rule_id) if hasattr(result, "rule_id") else "unknown",
                actor_id="system",
                old_data={},
                new_data={
                    "updated_condition_id": condition_id,
                    "field": field,
                    "operator": operator,
                    "value": value
                }
            )
            self.unit_of_work.collect([event])

            await self.unit_of_work.commit()

            return result
