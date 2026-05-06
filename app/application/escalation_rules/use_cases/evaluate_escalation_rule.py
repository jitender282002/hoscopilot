"""Evaluate Escalation Rule Use Case."""

from __future__ import annotations

from typing import Any, Dict

import opentelemetry.trace as trace

from app.domain.escalation_rules.interfaces import (
    EscalationRulesRepositoryInterface,
    EscalationConditionRepositoryInterface,
)

tracer = trace.get_tracer(__name__)


class EvaluateEscalationRuleUseCase:
    """Use case for evaluating an escalation rule."""

    def __init__(
        self,
        escalation_rules_repository: EscalationRulesRepositoryInterface,
        escalation_condition_repository: EscalationConditionRepositoryInterface,
        logger: Any,
    ):
        self._repository = escalation_rules_repository
        self._condition_repository = escalation_condition_repository
        self.logger = logger

    async def execute(self, rule_id: str, context: Dict[str, Any]) -> bool:
        """Evaluate an escalation rule against a context."""
        with tracer.start_as_current_span("escalation_rules.evaluate") as span:
            span.set_attribute("rule_id", str(rule_id))

            try:
                # 1. Fetch Rule
                rule = await self._repository.get_by_id(rule_id)
                if not rule:
                    self.logger.warning(f"Escalation rule {rule_id} not found")
                    return False

                if rule.status != "active":
                    self.logger.debug(f"Escalation rule {rule_id} is not active")
                    return False

                # 2. Evaluate Conditions
                # If no conditions, assuming it applies? Or always false?
                # Usually: All conditions must match (AND).
                if not rule.conditions:
                    return True

                match = True
                for condition in rule.conditions:
                    field = condition.get("field")
                    operator = condition.get("operator")
                    expected_value = condition.get("value")

                    actual_value = context.get(field)

                    if not self._evaluate_condition(
                        actual_value, operator, expected_value
                    ):
                        match = False
                        break

                span.set_attribute("evaluation_result", match)
                span.set_status(trace.Status(trace.StatusCode.OK))

                self.logger.debug(
                    f"Evaluated escalation rule {rule_id}: {match}",
                    extra={
                        "rule_id": rule_id,
                        "result": match,
                        "trace_id": span.get_span_context().trace_id,
                    },
                )

                return match

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to evaluate escalation rule: {str(e)}")
                raise

    def _evaluate_condition(self, actual: Any, operator: str, expected: Any) -> bool:
        """Evaluate a single condition."""
        if operator == "eq":
            return actual == expected
        elif operator == "neq":
            return actual != expected
        elif operator == "gt":
            return (
                actual > expected
                if actual is not None and expected is not None
                else False
            )
        elif operator == "lt":
            return (
                actual < expected
                if actual is not None and expected is not None
                else False
            )
        elif operator == "contains":
            return expected in actual if actual is not None else False
        elif operator == "in":
            return actual in expected if expected is not None else False
        return False
