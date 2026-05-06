"""Get Escalation Conditions Use Case."""
from typing import Any, List

from app.domain.escalation_rules.entities import EscalationCondition
from app.domain.escalation_rules.interfaces import (
    EscalationConditionRepositoryInterface,
)


class GetEscalationConditionsUseCase:
    """Use case for getting escalation conditions."""

    def __init__(
        self,
        escalation_condition_repository: EscalationConditionRepositoryInterface,
        logger: Any,
    ):
        self._repository = escalation_condition_repository
        self.logger = logger

    async def execute(self, rule_id: str) -> List[EscalationCondition]:
        return await self._repository.get_conditions_by_rule(rule_id)
