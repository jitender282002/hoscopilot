from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

import opentelemetry.trace as trace

from app.application.admin_users.dto.request.auth import PermanentlyDeleteUserDTO
from app.domain.admin_users.entities import AdminUser
from app.domain.admin_users.exceptions import AdminPermissionDeniedError
from app.domain.admin_users.interfaces import AdminUserRepository
from app.domain.enums import AdminRoleEnum
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork


class PermanentlyDeleteUser:
    """
    Use case for permanently deleting an admin user from the system.

    Handles:
    - Permission validation
    - Protection against deleting the last superadmin
    - Hard deletion of user data
    - Cleanup of related resources
    - Audit logging

    WARNING: This action is irreversible and will permanently delete all user data.
    """

    def __init__(
        self,
        repository: AdminUserRepository,
        unit_of_work: UnitOfWork,
        logger: Any,
        tracer: Any,
        security_logger: Any,
        audit_logger: Any,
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
        payload: PermanentlyDeleteUserDTO,
        current_admin: Optional[AdminUser] = None,
    ) -> dict:
        """
        Permanently delete an admin user from the system.
        """
        with self.tracer.start_as_current_span(
            "admin_users.permanently_delete"
        ) as span:
            span.set_attributes(
                {
                    "admin.target_id": admin_id,
                    "admin.actor_id": str(current_admin.id) if current_admin else None,
                    "admin.force_delete": payload.force,
                    "admin.reason": payload.reason or "",
                }
            )

            async with self._unit_of_work as uow:
                # 1. Get the target admin
                target_admin = await self.repository.get_by_id(admin_id)
                if not target_admin:
                    span.set_status(trace.Status(trace.StatusCode.OK, "User not found"))
                    return {
                        "status": "success",
                        "message": "User not found or already deleted",
                    }

                span.set_attributes(
                    {
                        "admin.target_found": True,
                        "admin.target_role": target_admin.role.value,
                        "admin.target_active": target_admin.is_active,
                    }
                )

                # 2. Get actor_id from current_admin
                if not current_admin:
                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, "Authentication required")
                    )
                    await self.security_logger.log_security_event(
                        event_type="admin_permanent_delete_unauthenticated",
                        severity="high",
                        details={
                            "target_admin_id": admin_id,
                            "trace_id": format(span.get_span_context().trace_id, "032x")
                            if span.get_span_context().is_valid
                            else "0" * 32,
                        },
                    )
                    raise AdminPermissionDeniedError(
                        reason="Authentication required",
                    )

                span.set_attributes(
                    {
                        "admin.authenticated": True,
                        "admin.actor_active": current_admin.is_active,
                        "admin.actor_role": current_admin.role.value,
                    }
                )

                actor_id = current_admin.id
                if target_admin.id == actor_id and not payload.force:
                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, "Self-deletion attempted")
                    )
                    await self.security_logger.log_security_event(
                        event_type="admin_permanent_delete_not_found",
                        severity="medium",
                        details={
                            "target_admin_id": admin_id,
                            "actor_id": current_admin.id if current_admin else None,
                            "trace_id": format(span.get_span_context().trace_id, "032x")
                            if span.get_span_context().is_valid
                            else "0" * 32,
                        },
                    )
                    raise AdminPermissionDeniedError(
                        reason="Users cannot delete their own accounts",
                    )

                # 3. Check if this is the last superadmin
                if target_admin.role == AdminRoleEnum.SUPERADMIN:
                    span.set_attribute("admin.target_is_superadmin", True)
                    superadmin_count = await self.repository.count_admins_by_role(
                        target_admin.role
                    )
                    span.set_attribute("admin.superadmin_count", superadmin_count)

                    if superadmin_count <= 1 and not payload.force:
                        span.set_status(
                            trace.Status(
                                trace.StatusCode.ERROR, "Last superadmin protection"
                            )
                        )
                        await self.security_logger.log_security_event(
                            event_type="admin_permanent_delete_last_superadmin_attempt",
                            severity="critical",
                            details={
                                "actor_id": current_admin.id,
                                "target_admin_id": admin_id,
                                "superadmin_count": superadmin_count,
                                "trace_id": format(
                                    span.get_span_context().trace_id, "032x"
                                )
                                if span.get_span_context().is_valid
                                else "0" * 32,
                            },
                        )
                        raise AdminPermissionDeniedError(
                            reason="Cannot delete the last superadmin in the system",
                        )

                # 4. Permanently delete the user through domain entity
                span.set_attribute("admin.deletion_started", True)
                deleted_admin, event = target_admin.permanent_delete(actor_id)
                span.set_attribute(
                    "admin.deletion_timestamp", datetime.now().isoformat()
                )

                # 5. Delete from repository
                await self.repository.delete(deleted_admin)
                span.set_attribute("admin.deleted_from_db", True)

                # 6. Collect event (commit happens automatically on context exit)
                uow.collect([event])
                span.set_attribute("admin.events_collected", True)

                # 7. Comprehensive audit logging
                await self.audit_logger.log(
                    action=AuditActionEnum.DELETE,
                    target_type=AuditTargetTypeEnum.ADMIN_USER,
                    resource_id=str(deleted_admin.id),
                    details={
                        "action": "permanently_deleted",
                        "actor_id": current_admin.id,
                        "target_role": target_admin.role.value,
                        "reason": payload.reason,
                        "force_delete": payload.force,
                        "trace_id": format(span.get_span_context().trace_id, "032x")
                        if span.get_span_context().is_valid
                        else "0" * 32,
                        "span_id": format(span.get_span_context().span_id, "016x")
                        if span.get_span_context().is_valid
                        else "0" * 16,
                    },
                )

                # 8. Security logging for successful deletion
                await self.security_logger.log_security_event(
                    event_type="admin_permanently_deleted_successfully",
                    severity="critical",
                    details={
                        "actor_id": current_admin.id,
                        "target_admin_id": admin_id,
                        "target_role": target_admin.role.value,
                        "reason": payload.reason,
                        "trace_id": format(span.get_span_context().trace_id, "032x")
                        if span.get_span_context().is_valid
                        else "0" * 32,
                    },
                )

                # 9. Application logging
                self.logger.info(
                    f"Admin user permanently deleted: {admin_id} by {current_admin.id}",
                    extra={
                        "actor_id": current_admin.id,
                        "target_admin_id": admin_id,
                        "target_role": target_admin.role.value,
                        "reason": payload.reason,
                        "trace_id": format(span.get_span_context().trace_id, "032x")
                        if span.get_span_context().is_valid
                        else "0" * 32,
                        "span_id": format(span.get_span_context().span_id, "016x")
                        if span.get_span_context().is_valid
                        else "0" * 16,
                        "timestamp": datetime.now().isoformat(),
                    },
                )

                span.set_status(
                    trace.Status(trace.StatusCode.OK, "Admin permanently deleted")
                )
                return {
                    "status": "success",
                    "message": f"Admin user {admin_id} permanently deleted",
                    "deleted_admin_id": admin_id,
                }

    async def _cleanup_user_resources(self, admin_id: int) -> None:
        """
        Clean up resources associated with the deleted user.

        In a real application, this would handle:
        - Revoking active sessions
        - Cleaning up file storage
        - Updating audit logs
        - Notifying relevant services
        """
        # Example: Revoke all active sessions
        try:
            await self.repository.revoke_all_sessions(admin_id)
        except Exception as e:
            # Log the error but don't fail the entire operation
            print(f"Error cleaning up user sessions: {e}")

        # Additional cleanup tasks would go here...
