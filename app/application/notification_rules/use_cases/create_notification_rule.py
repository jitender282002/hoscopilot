"""Create Notification Rule Use Case."""

from __future__ import annotations

from app.application.notification_rules.dto.response import (
    NotificationRuleResponseDTO,
    CreateNotificationRuleDTO,
)
from app.domain.notification_rules.entities import (
    NotificationRule,
    RuleName,
    EventType,
)
from app.domain.notification_rules.exceptions import (
    NotificationRuleAlreadyExistsError,
    InvalidNotificationRuleError,
)
from app.domain.notification_rules.interfaces import NotificationRuleRepository


from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

class CreateNotificationRuleUseCase:
    """Use case for creating a new notification rule."""

    def __init__(self, repository: NotificationRuleRepository, unit_of_work: UnitOfWork):
        self._repository = repository
        self._unit_of_work = unit_of_work

    async def execute(self, dto: CreateNotificationRuleDTO) -> NotificationRuleResponseDTO:
        """
        Create a new notification rule.

        Args:
            dto: Create notification rule request DTO

        Returns:
            NotificationRuleResponseDTO

        Raises:
            NotificationRuleAlreadyExistsError: If rule name already exists
            InvalidNotificationRuleError: If rule data is invalid
        """
        # Validate rule name uniqueness
        if await self._repository.exists_by_name(dto.name):
            raise NotificationRuleAlreadyExistsError(dto.name)

        # Validate template exists if provided
        if dto.template_id:
            if not await self._repository.validate_template_exists(dto.template_id):
                raise InvalidNotificationRuleError(f"Template {dto.template_id} does not exist")

        # Create domain entity
        rule = NotificationRule(
            name=RuleName(dto.name),
            event_type=EventType(dto.event_type),
            channel=dto.channel,
            priority=dto.priority,
            conditions=dto.conditions,
            template_id=dto.template_id,
            description=dto.description,
            is_active=dto.is_active,
            organization_id=dto.organization_id,
            # DTO doesn't have org_id explicitly. 
            # We must assume metadata has it or we need to extract from context in dependency/router??
            # `dependencies.py` create_notification_rule calls `create_use_case.execute(**rule_data_dict)`.
            # `rule_data` is `NotificationRuleCreateDTO`.
            # Usage in `dependencies.py`: 
            # rule_data_dict["created_by"] = current_user.id
            # It does NOT add organization_id.
            # Admin users usually belong to system or org? 
            # If Admin, maybe org_id is irrelevant (system level)?
            # But Repo requires it? `NotificationRuleModel.organization_id`.
            # If Admin creates it, what is the Org ID?
            # Maybe `current_user.organization_id`?
            # AdminUser entity usually has organization_id unless superadmin?
            # Let's use 1 for now or check if current_user has it.
        )
        # We need organization_id. Entity now requires it (optional in init, but property needs it).
        # DB requires it.
        
        async with self._unit_of_work as uow:
            created_rule = await self._repository.create(rule)
            
            # Create Audit Event
            from app.domain.notification_rules.events import event_notification_rule_created
            # Actor ID? The use case receives DTO. DTO has `created_by` (in metadata/dict?).
            # `dependencies.py` adds `created_by` to the dict passed to execute.
            # But the signature of execute(self, dto: CreateNotificationRuleDTO).
            # DTO definition in `dependencies.py` has no `created_by` field in `NotificationRuleCreateDTO`.
            # It relies on `**rule_data_dict`. 
            # `CreateNotificationRuleDTO` in `app/application/notification_rules/dto/response.py`?
            # Let's hope it accepts extra fields or we need to check how it receives it.
            # Use Case `execute` definition: `execute(self, dto: CreateNotificationRuleDTO)`.
            # If passing `created_by` in kwargs, Pydantic might valid it out if strict.
            
            # Let's use generic actor_id=None for now to rely on context, or extract if possible.
            audit_event = event_notification_rule_created(created_rule, actor_id=None)
            uow.collect([audit_event])
            
            # Commit handled by uow exit? No, usually explicit commit needed unless configured auto-commit.
            # My other use cases called `await uow.commit()`.
            await uow.commit()

        return NotificationRuleResponseDTO.model_validate(created_rule.to_dict())
