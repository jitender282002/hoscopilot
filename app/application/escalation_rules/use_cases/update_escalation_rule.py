"""Update Escalation Rule Use Case."""

from __future__ import annotations

from typing import Any, Dict

import opentelemetry.trace as trace

from app.application.escalation_rules.dto.response import EscalationRuleResponseDTO
from app.domain.escalation_rules.exceptions import EscalationRuleNotFoundError
from app.domain.escalation_rules.interfaces import EscalationRulesRepositoryInterface

tracer = trace.get_tracer(__name__)


class UpdateEscalationRuleUseCase:
    """Use case for updating an escalation rule."""

    def __init__(
        self,
        escalation_rules_repository: EscalationRulesRepositoryInterface,
        unit_of_work: Any,
        logger: Any,
        audit_logger: Any,
    ):
        self._repository = escalation_rules_repository
        self.unit_of_work = unit_of_work
        self.logger = logger
        self.audit_logger = audit_logger

    async def execute(
        self, rule_id: int, update_data: Dict[str, Any], current_user: Any = None
    ) -> EscalationRuleResponseDTO:
        """Update an escalation rule."""
        with tracer.start_as_current_span("escalation_rules.update") as span:
            span.set_attribute("rule_id", rule_id)
            if current_user:
                 span.set_attribute("actor_id", current_user.id)

            try:
                # Get existing rule
                rule = await self._repository.get_by_id(str(rule_id)) # UUID string conversion?
                if not rule:
                    span.set_attribute("found", False)
                    raise EscalationRuleNotFoundError(rule_id)

                span.set_attribute("found", True)

                # Update fields
                for key, value in update_data.items():
                    if hasattr(rule, key):
                        setattr(rule, key, value)

                async with self.unit_of_work:
                    # Save updates
                    await self._repository.update(rule)


                    # Create domain event
                    from app.domain.escalation_rules.events import event_rule_updated
                    event = event_rule_updated(
                        rule_id=str(rule.id),
                        actor_id=current_user.id if current_user else "system",
                        old_data={},
                        new_data=update_data
                    )
                    self.unit_of_work.collect([event])

                    await self.unit_of_work.commit()

                span.set_status(trace.Status(trace.StatusCode.OK))
                self.logger.info(
                    f"Updated escalation rule: {rule_id}",
                    extra={
                        "rule_id": rule_id,
                        "updated_fields": list(update_data.keys()),
                        "trace_id": span.get_span_context().trace_id,
                    },
                )

                return EscalationRuleResponseDTO.model_validate(rule.to_dict())

            except EscalationRuleNotFoundError:
                span.set_status(trace.Status(trace.StatusCode.ERROR, "Rule not found"))
                raise
            except Exception as e:
                await self.unit_of_work.rollback()
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to update escalation rule: {str(e)}")
                raise
