from __future__ import annotations

from app.application.org_roles.dto.request import UpdateOrgRoleDTO
from app.application.org_roles.dto.response import OrgRoleResponseDTO
from app.infrastructure.db.unit_of_work import UnitOfWork
from app.domain.org_roles.interfaces import OrgRoleRepository


class UpdateOrgRoleUseCase:
    def __init__(
        self, repository: OrgRoleRepository, unit_of_work: UnitOfWork, logger
    ) -> None:
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger

    async def execute(self, role_id: int, dto: UpdateOrgRoleDTO) -> OrgRoleResponseDTO:
        async with self._unit_of_work:
            role = await self._repository.get_by_id(role_id)
            if not role:
                raise ValueError("Role not found")

            if dto.name:
                # enforce unique per org
                exists = await self._repository.exists_by_name(
                    role.organization_id, dto.name
                )
                if exists and dto.name != role.name:
                    raise ValueError("Role name already exists in organization")

            validation_result = None
            if dto.permissions is not None:
                validation_result = await self._repository.validate_permissions(
                    dto.permissions
                )
                if not validation_result.is_valid:
                    raise ValueError(
                        f"Invalid permissions: {', '.join(validation_result.invalid_permissions)}"
                    )

                # Log any warnings from validation
                for warning in validation_result.warnings:
                    self._logger.warning(f"Permission validation warning: {warning}")

            updated = await self._repository.update(
                role,
                dto.name,
                validation_result.valid_permissions
                if dto.permissions is not None
                else None,
            )

            # Create audit event
            from app.domain.org_roles.events import event_org_role_updated

            old_data = {
                "name": role.name,
                "permissions": role.permissions,
            }
            new_data = {
                "name": updated.name,
                "permissions": updated.permissions,
            }

            role_event = event_org_role_updated(
                role=updated, 
                actor_id=None,
                old_data=old_data,
                new_data=new_data
            )
            self._unit_of_work.collect([role_event])

            await self._unit_of_work.commit()

            return OrgRoleResponseDTO(
                id=updated.id,
                organization_id=updated.organization_id,
                name=updated.name,
                permissions=(updated.permissions or {}).get("permissions", []),
                created_at=updated.created_at.isoformat()
                if updated.created_at
                else None,
                updated_at=updated.updated_at.isoformat()
                if updated.updated_at
                else None,
            )
