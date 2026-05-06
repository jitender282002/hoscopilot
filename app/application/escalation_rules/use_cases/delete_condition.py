"""Delete Escalation Condition Use Case."""
from typing import Any

from app.domain.escalation_rules.interfaces import (
    EscalationConditionRepositoryInterface,
)


class DeleteEscalationConditionUseCase:
    """Use case for deleting escalation conditions."""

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

    async def execute(self, condition_id: str) -> bool:
        async with self.unit_of_work:
            # 1. Fetch condition to get rule_id
            condition = await self._repository.get_condition(condition_id)
            rule_id = condition.rule_id if condition else "unknown"

            # 2. Delete condition
            deleted = await self._repository.delete_condition(condition_id)
            if not deleted:
                return False
            
            # 3. Create domain event
            from app.domain.escalation_rules.events import event_rule_updated
            event = event_rule_updated(
                rule_id=rule_id,
                actor_id="system",
                old_data={"deleted_condition_id": condition_id},
                new_data={}
            )
            self.unit_of_work.collect([event])
            
            await self.unit_of_work.commit()
            return True
