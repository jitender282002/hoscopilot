"""Get Escalation Rule Use Case."""

from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.application.escalation_rules.dto.response import EscalationRuleResponseDTO
from app.domain.escalation_rules.exceptions import EscalationRuleNotFoundError
from app.domain.escalation_rules.interfaces import EscalationRulesRepositoryInterface

tracer = trace.get_tracer(__name__)


class GetEscalationRuleUseCase:
    """Use case for getting a specific escalation rule."""

    def __init__(
        self,
        escalation_rules_repository: EscalationRulesRepositoryInterface,
        logger: Any,
    ):
        self._repository = escalation_rules_repository
        self.logger = logger

    async def execute(self, rule_id: str) -> EscalationRuleResponseDTO:
        """Get a specific escalation rule by ID."""
        with tracer.start_as_current_span("escalation_rules.get") as span:
            span.set_attribute("rule_id", rule_id)

            try:
                rule = await self._repository.get_by_id(rule_id)

                if not rule:
                    span.set_attribute("found", False)
                    self.logger.info(f"Escalation rule not found: {rule_id}")
                    raise EscalationRuleNotFoundError(rule_id)

                span.set_attribute("found", True)
                span.set_status(trace.Status(trace.StatusCode.OK))

                # self.logger.info(f"Retrieved escalation rule: {rule_id}") # Optional: keep it quiet for reads

                return EscalationRuleResponseDTO.model_validate(rule.to_dict())

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                if not isinstance(e, EscalationRuleNotFoundError):
                    self.logger.error(f"Failed to get escalation rule: {str(e)}")
                raise
