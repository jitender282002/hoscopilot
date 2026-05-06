"""Test Escalation Rule Use Case."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import opentelemetry.trace as trace

from app.application.escalation_rules.dto.response import (
    EscalationRuleTestResponseDTO,
    TriggerEscalationDTO,
)
from app.domain.escalation_rules.exceptions import (
    EscalationRuleNotFoundError,
    EscalationTriggerFailedError,
)
from app.domain.escalation_rules.interfaces import EscalationRulesRepositoryInterface

tracer = trace.get_tracer(__name__)


class TestEscalationRuleUseCase:
    """Use case for testing escalation rules with sample data."""

    def __init__(
        self,
        escalation_rules_repository: EscalationRulesRepositoryInterface,
        logger: Any,
    ):
        self._repository = escalation_rules_repository
        self.logger = logger

    async def execute(
        self, rule_id: int, dto: TriggerEscalationDTO
    ) -> EscalationRuleTestResponseDTO:
        """Test an escalation rule with sample event data."""
        with tracer.start_as_current_span("escalation_rules.test") as span:
            span.set_attribute("rule_id", rule_id)

            try:
                # Get the escalation rule
                rule = await self._repository.get_by_id(rule_id)
                if not rule:
                    raise EscalationRuleNotFoundError(rule_id)

                # Test if escalation should occur
                should_escalate = rule.should_escalate(
                    dto.event_data, dto.elapsed_minutes
                )

                span.set_attribute("should_escalate", should_escalate)

                # Calculate timeout timestamp
                start_time = datetime.now(timezone.utc)
                timeout_at = rule.get_timeout_at(start_time)

                # Determine trigger reason
                trigger_reason = "Not triggered"
                if should_escalate:
                    if rule.trigger.value == "timeout":
                        trigger_reason = f"Timeout after {dto.elapsed_minutes} minutes"
                    elif rule.trigger.value == "severity":
                        trigger_reason = f"High severity: {dto.event_data.get('severity', 'unknown')}"
                    elif rule.trigger.value == "no_response":
                        trigger_reason = "No response received"

                span.set_attribute("trigger_reason", trigger_reason)
                span.set_status(trace.Status(trace.StatusCode.OK))

                self.logger.info(
                    f"Tested escalation rule {rule_id}: should_escalate={should_escalate}",
                    extra={
                        "rule_id": rule_id,
                        "should_escalate": should_escalate,
                        "trigger_reason": trigger_reason,
                        "trace_id": span.get_span_context().trace_id,
                    },
                )

                return EscalationRuleTestResponseDTO(
                    rule_id=rule_id,
                    rule_name=rule.name,
                    should_escalate=should_escalate,
                    timeout_at=timeout_at,
                    trigger_reason=trigger_reason,
                    event_data=dto.event_data,
                )

            except EscalationRuleNotFoundError:
                span.set_status(trace.Status(trace.StatusCode.ERROR, "Rule not found"))
                raise
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to test escalation rule: {str(e)}")
                raise EscalationTriggerFailedError(rule_id, str(e)) from e
