"""Update Notification Rule Use Case."""

from __future__ import annotations

from app.application.notification_rules.dto.response import (
    NotificationRuleResponseDTO,
    UpdateNotificationRuleDTO,
)
from app.domain.notification_rules.entities import (
    NotificationRule,
    RuleName,
    EventType,
)
from app.domain.notification_rules.exceptions import (
    NotificationRuleNotFoundError,
    NotificationRuleAlreadyExistsError,
    InvalidNotificationRuleError,
)
from app.domain.notification_rules.interfaces import NotificationRuleRepository


from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

class UpdateNotificationRuleUseCase:
    """Use case for updating an existing notification rule."""

    def __init__(self, repository: NotificationRuleRepository, unit_of_work: UnitOfWork):
        self._repository = repository
        self._unit_of_work = unit_of_work

    async def execute(
        self,
        rule_id: int,
        dto: UpdateNotificationRuleDTO
    ) -> NotificationRuleResponseDTO:
        """
        Update an existing notification rule.

        Args:
            rule_id: The rule ID
            dto: Update notification rule request DTO

        Returns:
            NotificationRuleResponseDTO

        Raises:
            NotificationRuleNotFoundError: If rule not found
            NotificationRuleAlreadyExistsError: If rule name already exists
            InvalidNotificationRuleError: If rule data is invalid
        """
        # Get existing rule
        existing_rule = await self._repository.get_by_id(rule_id)
        if not existing_rule:
            raise NotificationRuleNotFoundError(rule_id)

        # Validate name uniqueness if name changed
        if dto.name != existing_rule.name:
            if not await self._repository.validate_name_uniqueness(dto.name, rule_id):
                raise NotificationRuleAlreadyExistsError(dto.name)

        # Validate template exists if provided
        if dto.template_id:
            if not await self._repository.validate_template_exists(dto.template_id):
                raise InvalidNotificationRuleError(f"Template {dto.template_id} does not exist")

        # Create updated domain entity
        updated_rule = NotificationRule(
            name=RuleName(dto.name),
            event_type=EventType(dto.event_type),
            channel=dto.channel,
            priority=dto.priority,
            conditions=dto.conditions,
            template_id=dto.template_id,
            description=dto.description,
            is_active=dto.is_active,
            id=rule_id,
            organization_id=existing_rule.organization_id,
            created_at=existing_rule.created_at,
            updated_at=existing_rule.updated_at,
        )

        async with self._unit_of_work as uow:
            # Save updated rule
            saved_rule = await self._repository.update(updated_rule)
            
            # Audit Event
            from app.domain.notification_rules.events import event_notification_rule_updated
            old_data = existing_rule.to_dict()
            new_data = saved_rule.to_dict()
            
            audit_event = event_notification_rule_updated(
                saved_rule, 
                actor_id=None, 
                old_data=old_data, 
                new_data=new_data
            )
            uow.collect([audit_event])
            
            await uow.commit()

        return NotificationRuleResponseDTO.model_validate(saved_rule.to_dict())
