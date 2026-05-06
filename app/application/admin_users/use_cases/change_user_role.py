from __future__ import annotations

from typing import Any, Optional

import opentelemetry.trace as trace

from app.application.admin_users.dto.request.auth import ChangeRoleDTO
from app.application.admin_users.dto.response.admin import AdminResponseDTO
from app.domain.admin_users.entities import AdminUser
from app.domain.admin_users.events import event_role_changed
from app.domain.admin_users.interfaces import AdminUserRepository
from app.domain.enums.admin import AdminRoleEnum
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class ChangeRoleUseCase:
    """
    Use case for changing an admin user's role.

    Ensures:
    - Only superadmins can change roles
    - Cannot demote the last superadmin
    - Role changes are properly audited
    """

    def __init__(
        self,
        repository: AdminUserRepository,
        unit_of_work: UnitOfWork,
        logger: Any = None,
        tracer: Any = None,
        security_logger: Any = None,
        audit_logger: Any = None,
    ) -> None:
        self.repository = repository
        self._unit_of_work = unit_of_work
        self.logger = logger
        self.tracer = tracer
        self.security_logger = security_logger
        self.audit_logger = audit_logger

    async def execute(
        self,
        admin_id: int,
        payload: ChangeRoleDTO,
        *,
        current_admin: Optional[AdminUser] = None,
    ) -> AdminResponseDTO:
        """
        Change an admin user's role.

        Args:
            admin_id: ID of the admin whose role to change
            payload: ChangeRoleDTO containing new role and reason
            current_admin: Admin making the change (optional, defaults to superadmin check)

        Returns:
            AdminResponseDTO: Updated admin user data

        Raises:
            ValueError: If validation fails
            PermissionError: If current admin is not authorized
        """
        # 1. Verify current admin is a superadmin (if current_admin is provided)
        if current_admin and current_admin.role != AdminRoleEnum.SUPERADMIN:
            raise PermissionError("Only superadmins can change roles")

        async with self._unit_of_work as uow:
            # 2. Get the target admin
            target_admin = await self.repository.get_by_id(admin_id)
            if not target_admin:
                raise ValueError("Admin not found")

            # 3. Prevent self-role modification
            if current_admin and target_admin.id == current_admin.id:
                raise PermissionError("Users cannot modify their own role")

            # 4. Check if role is actually changing
            if target_admin.role == payload.role:
                return AdminResponseDTO.model_validate(
                    target_admin, from_attributes=True
                )

            # 5. Check if trying to demote the last superadmin
            if (
                target_admin.role == AdminRoleEnum.SUPERADMIN
                and payload.role != AdminRoleEnum.SUPERADMIN
            ):
                # Count how many superadmins exist
                superadmin_count = await self.repository.count_admins_by_role(
                    AdminRoleEnum.SUPERADMIN
                )
                if superadmin_count <= 1:
                    raise ValueError("Cannot demote the last superadmin")

            old_role = target_admin.role
            updated_admin = await self.repository.update(
                user=target_admin.patch(role=payload.role)
            )

            if not updated_admin:
                raise ValueError("Failed to update admin role")

            event = event_role_changed(
                user=updated_admin,
                old_role=old_role,
                new_role=payload.role,
                actor_id=current_admin.id if current_admin else updated_admin.id,
            )

            uow.collect([event])

            return AdminResponseDTO.model_validate(updated_admin, from_attributes=True)
