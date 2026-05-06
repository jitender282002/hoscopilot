from __future__ import annotations

from typing import List

from app.application.org_roles.dto.response import OrgRoleResponseDTO
from app.domain.org_roles.interfaces import OrgRoleRepository
from app.infrastructure.db.unit_of_work import UnitOfWork


class ListOrgRolesUseCase:
    def __init__(
        self, repository: OrgRoleRepository, unit_of_work: UnitOfWork, logger
    ) -> None:
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger

    async def execute(self, organization_id: int) -> List[OrgRoleResponseDTO]:
        async with self._unit_of_work:
            roles = await self._repository.list_by_org(organization_id)
            return [
                OrgRoleResponseDTO(
                    id=r.id,
                    organization_id=r.organization_id,
                    name=r.name,
                    permissions=(r.permissions or {}).get("permissions", []),
                    created_at=r.created_at.isoformat() if r.created_at else None,
                    updated_at=r.updated_at.isoformat() if r.updated_at else None,
                )
                for r in roles
            ]
