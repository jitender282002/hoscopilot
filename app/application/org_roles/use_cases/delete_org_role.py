from __future__ import annotations

from app.infrastructure.db.unit_of_work import UnitOfWork
from app.domain.org_roles.interfaces import OrgRoleRepository


class DeleteOrgRoleUseCase:
    def __init__(
        self, repository: OrgRoleRepository, unit_of_work: UnitOfWork, logger
    ) -> None:
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger

    async def execute(self, role_id: int) -> None:
        async with self._unit_of_work:
            role = await self._repository.get_by_id(role_id)
            if not role:
                raise ValueError("Role not found")
            # Create audit event
            from app.domain.org_roles.events import event_org_role_deleted
            role_event = event_org_role_deleted(role=role, actor_id=None)
            self._unit_of_work.collect([role_event])

            await self._repository.delete(role)
            await self._unit_of_work.commit()
