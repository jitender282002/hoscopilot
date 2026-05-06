"""List Escalation Rules Use Case."""

from __future__ import annotations

from typing import Any
from typing import Optional

import opentelemetry.trace as trace

from app.application.escalation_rules.dto.response import (
    EscalationRuleListResponseDTO,
    EscalationRuleResponseDTO,
)
from app.domain.escalation_rules.entities import EscalationStatus, EscalationTrigger
from app.domain.escalation_rules.interfaces import EscalationRulesRepositoryInterface

tracer = trace.get_tracer(__name__)


class ListEscalationRulesUseCase:
    """Use case for listing escalation rules with pagination and filtering."""

    def __init__(
        self,
        escalation_rules_repository: EscalationRulesRepositoryInterface,
        logger: Any,
    ):
        self._repository = escalation_rules_repository
        self.logger = logger

    async def execute(
        self,
        page: int = 1,
        limit: int = 20,
        notification_rule_id: Optional[int] = None,
        status: Optional[EscalationStatus] = None,
        trigger: Optional[EscalationTrigger] = None,
    ) -> EscalationRuleListResponseDTO:
        """List escalation rules with pagination and filtering."""
        with tracer.start_as_current_span("escalation_rules.list") as span:
            span.set_attribute("page", page)
            span.set_attribute("limit", limit)
            if notification_rule_id:
                span.set_attribute("notification_rule_id", notification_rule_id)
            if status:
                span.set_attribute("status", str(status))

            try:
                rules, total = await self._repository.list_all(
                    page=page,
                    limit=limit,
                    notification_rule_id=notification_rule_id,
                    status=status,
                    trigger=trigger,
                )

                span.set_attribute("result_count", len(rules))
                span.set_attribute("total_count", total)
                span.set_status(trace.Status(trace.StatusCode.OK))

                # Log only if significant filtering or errors, or debug
                self.logger.debug(
                    f"Listed escalation rules: {len(rules)}/{total}",
                    extra={
                        "page": page,
                        "limit": limit,
                        "trace_id": span.get_span_context().trace_id,
                    },
                )

                rule_dtos = [
                    EscalationRuleResponseDTO.model_validate(rule.to_dict())
                    for rule in rules
                ]

                return EscalationRuleListResponseDTO(
                    rules=rule_dtos, total=total, page=page, limit=limit
                )

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to list escalation rules: {str(e)}")
                raise
