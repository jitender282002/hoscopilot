"""Delete Notification Rule Use Case."""

from __future__ import annotations

from app.domain.notification_rules.interfaces import NotificationRuleRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

class DeleteNotificationRuleUseCase:
    """Use case for deleting a notification rule."""

    def __init__(self, repository: NotificationRuleRepository, unit_of_work: UnitOfWork):
        self._repository = repository
        self._unit_of_work = unit_of_work

    async def execute(self, rule_id: int) -> None:
        """
        Delete a notification rule.
        """
        async with self._unit_of_work as uow:
            # Check if exists
            # Repository delete might handle it or we check first?
            # Repo implementation (Step 1151) uses session.get and delete.
            # If not found, it silently does nothing (or we should raise error?).
            # Repo impl: `if db_rule: delete`. Safely creates events?
            
            # We need the rule data for event logging! 
            # Repo delete returns None.
            # So Use Case should get it first.
            
            rule = await self._repository.get_by_id(rule_id)
            if not rule:
                # Rule not found. Raise error or return?
                # Usually raise NotFound.
                raise ValueError(f"Rule {rule_id} not found")
            
            await self._repository.delete(rule_id)
            
            # Audit log
            from app.domain.notification_rules.events import event_notification_rule_deleted
            audit_event = event_notification_rule_deleted(rule, actor_id=None)
            uow.collect([audit_event])
            
            await uow.commit()
