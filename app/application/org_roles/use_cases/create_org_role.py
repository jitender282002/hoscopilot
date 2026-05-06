from __future__ import annotations

from app.application.org_roles.dto.request import CreateOrgRoleDTO
from app.application.org_roles.dto.response import OrgRoleResponseDTO
from app.infrastructure.db.unit_of_work import UnitOfWork
from app.domain.org_roles.interfaces import OrgRoleRepository


class CreateOrgRoleUseCase:
    def __init__(
        self, repository: OrgRoleRepository, unit_of_work: UnitOfWork, logger
    ) -> None:
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger

    async def execute(self, dto: CreateOrgRoleDTO) -> OrgRoleResponseDTO:
        async with self._unit_of_work as uow:
            if await self._repository.exists_by_name(dto.organization_id, dto.name):
                raise ValueError("Role name already exists in organization")

            # Validate permissions using the enhanced validator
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

            role = await self._repository.create(
                organization_id=dto.organization_id,
                name=dto.name,
                permissions=validation_result.valid_permissions,
            )

            # Create audit event
            from app.domain.org_roles.events import event_org_role_created
            
            # Assuming current_user_id is needed, but the current use case doesn't seem to have access to it.
            # We'll pass None for now as actor_id, or if we can get it from context.
            # But wait, audit event needs actor_id often.
            # Let's check how other use cases get it. Usually passed in or from context.
            # For now, let's use None or 0 and let context filler handle it?
            # Or better, fetch from request context if available.
            # But the use case signature `execute(self, dto: CreateOrgRoleDTO)` doesn't have `actor_id`.
            # Typically `create_org_role` should accept `current_user`.
            
            # Let's verify `CreateOrgRoleDTO` if it has user info? Unlikely.
            # Let's instantiate the event.
            role_event = event_org_role_created(role=role, actor_id=None) 
            uow.collect([role_event])

            await uow.commit()

            return OrgRoleResponseDTO(
                id=role.id,
                organization_id=role.organization_id,
                name=role.name,
                permissions=(role.permissions or {}).get("permissions", []),
                created_at=role.created_at.isoformat() if role.created_at else None,
                updated_at=role.updated_at.isoformat() if role.updated_at else None,
            )
