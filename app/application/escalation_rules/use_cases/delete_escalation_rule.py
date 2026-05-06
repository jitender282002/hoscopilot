"""Delete Escalation Rule Use Case."""

from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.domain.escalation_rules.exceptions import EscalationRuleNotFoundError
from app.domain.escalation_rules.interfaces import EscalationRulesRepositoryInterface

tracer = trace.get_tracer(__name__)


class DeleteEscalationRuleUseCase:
    """Use case for deleting an escalation rule."""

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

    async def execute(self, rule_id: str, current_user: Any = None) -> None:
        """Delete an escalation rule."""
        with tracer.start_as_current_span("escalation_rules.delete") as span:
            span.set_attribute("rule_id", str(rule_id))
            if current_user:
                span.set_attribute("actor_id", current_user.id)

            try:
                # Check existance
                rule = await self._repository.get_by_id(str(rule_id))
                if not rule:
                    span.set_attribute("found", False)
                    raise EscalationRuleNotFoundError(rule_id)

                span.set_attribute("found", True)

                async with self.unit_of_work:
                    # Delete rule
                    await self._repository.delete(str(rule_id))


                    # Create domain event
                    from app.domain.escalation_rules.events import event_rule_deleted
                    event = event_rule_deleted(
                        rule_id=str(rule_id),
                        actor_id=current_user.id if current_user else "system",
                        deleted_data={"rule_name": rule.name if hasattr(rule, "name") else None}
                    )
                    self.unit_of_work.collect([event])

                    await self.unit_of_work.commit()

                span.set_status(trace.Status(trace.StatusCode.OK))
                self.logger.info(
                    f"Deleted escalation rule: {rule_id}",
                    extra={
                        "rule_id": rule_id,
                        "trace_id": span.get_span_context().trace_id,
                    },
                )

            except EscalationRuleNotFoundError:
                span.set_status(trace.Status(trace.StatusCode.ERROR, "Rule not found"))
                raise
            except Exception as e:
                await self.unit_of_work.rollback()
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to delete escalation rule: {str(e)}")
                raise
