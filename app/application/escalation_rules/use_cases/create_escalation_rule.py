"""Create Escalation Rule Use Case."""

from __future__ import annotations

import opentelemetry.trace as trace

from app.application.escalation_rules.dto.response import (
    EscalationRuleResponseDTO,
    CreateEscalationRuleDTO,
)
from app.domain.escalation_rules.entities import (
    EscalationRule,
    RuleName,
    NotificationRuleId,
    EscalationLevel,
    EscalationStatus,
)
from app.domain.escalation_rules.exceptions import (
    InvalidEscalationRuleError,
    NotificationRuleNotFoundError,
    EscalationLevelConflictError,
)
from app.domain.escalation_rules.interfaces import EscalationRulesRepositoryInterface

tracer = trace.get_tracer(__name__)


class CreateEscalationRuleUseCase:
    """Use case for creating a new escalation rule."""

    def __init__(
        self,
        escalation_rules_repository: EscalationRulesRepositoryInterface,
        unit_of_work: Any,
        logger: Any,
        audit_logger: Any,
        escalation_condition_repository: Any = None,
        settings: Any = None,
    ):
        self._repository = escalation_rules_repository
        self.unit_of_work = unit_of_work
        self.logger = logger
        self.audit_logger = audit_logger
        self.escalation_condition_repository = escalation_condition_repository
        self.settings = settings

    async def execute(self, dto: CreateEscalationRuleDTO) -> EscalationRuleResponseDTO:
        """Create a new escalation rule."""
        with tracer.start_as_current_span("escalation_rules.create") as span:
            span.set_attribute("notification_rule_id", dto.notification_rule_id)
            span.set_attribute("level", dto.level)

            try:
                # Validate notification rule exists
                if not await self._repository.validate_notification_rule_exists(
                    dto.notification_rule_id
                ):
                    raise NotificationRuleNotFoundError(dto.notification_rule_id)

                # Validate level uniqueness
                if not await self._repository.validate_level_uniqueness(
                    dto.notification_rule_id, dto.level
                ):
                    raise EscalationLevelConflictError(
                        dto.notification_rule_id, dto.level
                    )

                # Validate timeout
                if dto.timeout_minutes <= 0:
                    raise InvalidEscalationRuleError("Timeout minutes must be positive")

                # Validate channels
                if not dto.channels:
                    raise InvalidEscalationRuleError("Channels cannot be empty")

                # Create domain entity
                # Create domain entity
                rule = EscalationRule(
                    organization_id=dto.organization_id,
                    name=RuleName(
                        f"Level {dto.level} - Rule {dto.notification_rule_id}"
                    ),
                    notification_rule_id=NotificationRuleId(dto.notification_rule_id),
                    level=EscalationLevel(dto.level),
                    trigger=dto.trigger,
                    timeout_minutes=dto.timeout_minutes,
                    channels=dto.channels,
                    recipient_roles=dto.recipient_roles,
                    recipient_users=[
                        str(u) for u in dto.recipient_users
                    ],  # Convert ints to strs for entity
                    status=EscalationStatus.ACTIVE,
                    conditions=[dto.conditions]
                    if isinstance(dto.conditions, dict)
                    else dto.conditions,  # Handle Dict vs List
                    description=dto.description,
                )

                async with self.unit_of_work:
                    # Save rule
                    created_rule = await self._repository.create(rule)

                    # Audit log via domain event
                    from app.domain.escalation_rules.events import event_rule_created

                    event = event_rule_created(
                        rule_id=str(created_rule.id)
                        if hasattr(created_rule, "id")
                        else "",
                        actor_id="system",
                        data={
                            "notification_rule_id": dto.notification_rule_id,
                            "level": dto.level,
                            "name": str(created_rule.name),
                        },
                    )
                    self.unit_of_work.collect([event])

                    await self.unit_of_work.commit()

                span.set_status(trace.Status(trace.StatusCode.OK))
                self.logger.info(
                    f"Created escalation rule for notification rule {dto.notification_rule_id}",
                    extra={
                        "notification_rule_id": dto.notification_rule_id,
                        "level": dto.level,
                        "rule_id": getattr(created_rule, "id", None),
                        "trace_id": span.get_span_context().trace_id,
                    },
                )

                return EscalationRuleResponseDTO.model_validate(created_rule.to_dict())

            except Exception as e:
                await self.unit_of_work.rollback()
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self.logger.error(f"Failed to create escalation rule: {str(e)}")
                raise
