from __future__ import annotations

from typing import Optional, Dict, Any

import opentelemetry.trace as trace

from app.application.admin_users.dto.request.update import UpdateAdminDTO
from app.application.admin_users.dto.response.admin import AdminResponseDTO
from app.domain.admin_users.entities import AdminUser
from app.domain.admin_users.exceptions import (
    AdminPermissionDeniedError,
    AdminUserAlreadyExists,
    AdminNotFoundError,
    AdminDomainError,
)
from app.domain.admin_users.interfaces import AdminUserRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.domain.shared.value_objects.email import Email
from app.domain.shared.value_objects.username import Username

tracer = trace.get_tracer(__name__)


class UpdateAdminUseCase:
    """
    Use case for updating an admin user's profile with proper validation and permissions.

    Handles:
    - Permission checks
    - Field validation
    - Audit logging
    - Concurrency control
    """

    def __init__(
        self,
        repository: AdminUserRepository,
        unit_of_work: UnitOfWork,
        logger,
        audit_logger: Any,
        security_logger: Any,
    ) -> None:
        self._repository = repository
        self._unit_of_work = unit_of_work
        self._logger = logger
        self._audit_logger = audit_logger
        self._security_logger = security_logger

    async def execute(
        self,
        admin_id: int,
        dto: UpdateAdminDTO,
        *,
        updated_by: Optional[AdminUser] = None,
    ) -> AdminResponseDTO:
        with tracer.start_as_current_span("admin_users.update_profile") as span:
            span.set_attribute("admin_id", admin_id)
            if updated_by:
                span.set_attribute("updated_by", updated_by.id)

            self._logger.info(f"Updating admin user {admin_id}")

            try:
                async with self._unit_of_work as uow:
                    admin = await self._get_admin(admin_id)

                    if not admin:
                        span.set_status(
                            trace.Status(trace.StatusCode.ERROR, "Admin not found")
                        )
                        raise AdminNotFoundError(admin_id)

                    # Security Check
                    try:
                        await self._check_permissions(
                            admin=admin, updated_by=updated_by
                        )
                    except AdminPermissionDeniedError as e:
                        # Log Security Failures
                        await self._security_logger.log_security_event(
                            event_type="admin_update_permission_denied",
                            severity="high",
                            details={
                                "actor_id": updated_by.id if updated_by else None,
                                "target_admin_id": admin_id,
                                "reason": str(e),
                                "trace_id": span.get_span_context().trace_id,
                            },
                        )
                        raise

                    # Detect if this is a self-update
                    is_self_update = (
                        updated_by is not None and admin.id == updated_by.id
                    )

                    update_data = self._prepare_update_data(
                        dto=dto, is_self_update=is_self_update
                    )

                    await self._check_for_conflicts(admin, update_data)
                    updated_entity = self._apply_updates(
                        admin=admin, update_data=update_data, updated_by=updated_by
                    )
                    updated_admin = await self._repository.update(user=updated_entity)

                    if not updated_admin:
                        span.set_status(
                            trace.Status(trace.StatusCode.ERROR, "Update failed")
                        )
                        raise AdminDomainError("Failed to update admin user")

                    # Audit logging
                    # Audit logging via domain event
                    from app.domain.admin_users.events import event_user_updated

                    event = event_user_updated(
                        user=updated_entity,
                        actor_id=updated_by.id if updated_by else 0,
                        old_data=admin.to_dict(),
                        new_data=update_data,
                    )
                    # 5. Collect events (commit happens automatically on context exit)
                    uow.collect([event])
                    span.set_attribute("admin.events_collected", True)

                    # Security Success Log
                    await self._security_logger.log_security_event(
                        event_type="admin_update_success",
                        severity="low",
                        details={
                            "actor_id": updated_by.id if updated_by else None,
                            "target_admin_id": admin_id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )

                    self._logger.info(f"Admin user {admin_id} updated successfully")
                    span.set_status(trace.Status(trace.StatusCode.OK))

                    return AdminResponseDTO.model_validate(
                        updated_admin, from_attributes=True
                    )
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self._logger.error(f"Failed to update admin {admin_id}: {str(e)}")
                raise

    async def _get_admin(self, admin_id: int) -> AdminUser:
        """Retrieve and validate admin user."""
        admin = await self._repository.get_by_id(admin_id)
        if not admin:
            self._logger.warning(f"Admin not found: {admin_id}")
            raise AdminNotFoundError(admin_id)
        return admin

    @staticmethod
    async def _check_permissions(
        admin: AdminUser, updated_by: Optional[AdminUser]
    ) -> None:
        """Check if the current user has permission to update this admin."""
        if updated_by is None:
            return

        if admin.id == updated_by.id:
            return

        if not updated_by.role.can_manage_admins():
            raise AdminPermissionDeniedError(
                "Insufficient permissions to update admin users"
            )

    @staticmethod
    def _prepare_update_data(
        dto: UpdateAdminDTO, is_self_update: bool = False
    ) -> Dict[str, Any]:
        """Prepare update data from DTO."""
        update_data = dto.model_dump(exclude_unset=True)

        # For self-updates, restrict role and active status changes
        if is_self_update:
            # Remove sensitive fields that shouldn't be changed in self-updates
            update_data.pop("role", None)
            update_data.pop("is_active", None)
            update_data.pop("updated_by", None)  # This is handled separately

        # Remove None values
        return {k: v for k, v in update_data.items() if v is not None}

    async def _check_for_conflicts(
        self, admin: AdminUser, update_data: Dict[str, Any]
    ) -> None:
        """Check for email/username conflicts."""
        if "email" in update_data and update_data["email"] != admin.email.value:
            if await self._repository.get_by_email(update_data["email"]):
                raise AdminUserAlreadyExists(update_data["email"])

        if (
            "username" in update_data
            and update_data["username"] != admin.username.value
        ):
            if await self._repository.get_by_username(update_data["username"]):
                raise AdminUserAlreadyExists(update_data["username"])

    @staticmethod
    def _apply_updates(
        admin: AdminUser,
        update_data: Dict[str, Any],
        updated_by: Optional[AdminUser] = None,
    ) -> AdminUser:
        """Apply updates to admin entity, converting strings to value objects as needed."""
        # Set updated_by if provided
        if updated_by is not None:
            update_data["updated_by"] = updated_by.id

        # Convert string email to Email value object if present
        if "email" in update_data and update_data["email"] is not None:
            update_data["email"] = Email(update_data["email"])

        # Convert string username to Username value object if present
        if "username" in update_data and update_data["username"] is not None:
            update_data["username"] = Username(update_data["username"])

        return admin.patch(**update_data)
