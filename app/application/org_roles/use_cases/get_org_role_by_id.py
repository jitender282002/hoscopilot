from __future__ import annotations

from app.application.org_roles.dto.response import OrgRoleResponseDTO
from app.infrastructure.db.unit_of_work import UnitOfWork
from app.domain.org_roles.interfaces import OrgRoleRepository


class GetOrgRoleByIdUseCase:
    def __init__(
        self, repository: OrgRoleRepository, unit_of_work: UnitOfWork, logger
    ) -> None:
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger

    async def execute(self, role_id: int) -> OrgRoleResponseDTO:
        async with self._unit_of_work:
            role = await self._repository.get_by_id(role_id)
            if not role:
                raise ValueError("Role not found")
            return OrgRoleResponseDTO(
                id=role.id,
                organization_id=role.organization_id,
                name=role.name,
                permissions=(role.permissions or {}).get("permissions", []),
                created_at=role.created_at.isoformat() if role.created_at else None,
                updated_at=role.updated_at.isoformat() if role.updated_at else None,
            )
