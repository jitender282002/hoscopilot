"""Use case for restoring admin users."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional, TYPE_CHECKING

import opentelemetry.trace as trace

from app.domain.admin_users.entities import AdminUser
from app.domain.admin_users.exceptions import (
    AdminNotFoundError,
    AdminPermissionDeniedError,
)
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum

if TYPE_CHECKING:
    from app.domain.admin_users.entities import AdminUser


class RestoreAdminUserUseCase:
    """Restore a soft-deleted admin user."""

    def __init__(
        self,
        repository: Any,
        unit_of_work: Any,
        logger: Any,
        tracer: Any,
        security_logger: Any,
        audit_logger: Any,
    ) -> None:
        self._repository = repository
        self._unit_of_work = unit_of_work
        self.logger = logger
        self.tracer = tracer
        self.security_logger = security_logger
        self.audit_logger = audit_logger

    async def execute(
        self, admin_id: int, current_admin: Optional["AdminUser"] = None
    ) -> "AdminUser":
        """
        Restore a soft-deleted admin user.
        """
        with self.tracer.start_as_current_span("admin_users.restore") as span:
            span.set_attributes(
                {
                    "admin.target_id": admin_id,
                    "admin.actor_id": str(current_admin.id) if current_admin else None,
                }
            )

            async with self._unit_of_work as uow:
                # Get the soft-deleted user (include deleted records)
                admin = await self._repository.get_by_id_including_deleted(admin_id)

                if not admin:
                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, "Admin not found")
                    )
                    await self.security_logger.log_security_event(
                        event_type="admin_restore_not_found",
                        severity="medium",
                        details={
                            "target_admin_id": admin_id,
                            "actor_id": current_admin.id if current_admin else None,
                            "trace_id": format(span.get_span_context().trace_id, "032x")
                            if span.get_span_context().is_valid
                            else "0" * 32,
                        },
                    )
                    raise AdminNotFoundError(admin_id=admin_id)

                span.set_attributes(
                    {
                        "admin.target_found": True,
                        "admin.target_deleted": admin.is_deleted,
                        "admin.target_active": admin.is_active,
                        "admin.target_role": admin.role.value,
                    }
                )

                # Validate authentication
                if not current_admin:
                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, "Authentication required")
                    )
                    await self.security_logger.log_security_event(
                        event_type="admin_restore_unauthenticated",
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

                # Check if user is actually deleted
                if not admin.is_deleted:
                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, "Admin not deleted")
                    )
                    await self.security_logger.log_security_event(
                        event_type="admin_restore_not_deleted",
                        severity="low",
                        details={
                            "target_admin_id": admin_id,
                            "actor_id": current_admin.id,
                            "trace_id": format(span.get_span_context().trace_id, "032x")
                            if span.get_span_context().is_valid
                            else "0" * 32,
                        },
                    )
                    raise AdminPermissionDeniedError(
                        reason=f"Admin {admin_id} is not deleted and cannot be restored",
                    )

                # Prevent self-restore
                if current_admin.id == admin_id:
                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, "Self-restore attempted")
                    )
                    await self.security_logger.log_security_event(
                        event_type="admin_restore_self_attempt",
                        severity="high",
                        details={
                            "actor_id": current_admin.id,
                            "target_admin_id": admin_id,
                            "trace_id": format(span.get_span_context().trace_id, "032x")
                            if span.get_span_context().is_valid
                            else "0" * 32,
                        },
                    )
                    raise AdminPermissionDeniedError(
                        reason="Users cannot restore their own accounts",
                    )

                # Verify actor is active
                if not current_admin.is_active:
                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, "Actor not active")
                    )
                    await self.security_logger.log_security_event(
                        event_type="admin_restore_inactive_actor",
                        severity="high",
                        details={
                            "actor_id": current_admin.id,
                            "target_admin_id": admin_id,
                            "trace_id": format(span.get_span_context().trace_id, "032x")
                            if span.get_span_context().is_valid
                            else "0" * 32,
                        },
                    )
                    raise AdminPermissionDeniedError(
                        reason=f"Actor {current_admin.id} is not active",
                    )

                # Restore the user (sets is_deleted=False, deleted_at=None, is_active=True)
                span.set_attribute("admin.restore_started", True)
                restored_admin, event = admin.restore(actor_id=current_admin.id)
                span.set_attribute(
                    "admin.restore_timestamp", restored_admin.updated_at.isoformat()
                )

                # Update in repository
                updated_admin = await self._repository.update(restored_admin)
                span.set_attribute("admin.changes_saved", True)

                # Collect event (commit happens automatically on context exit)
                uow.collect([event])
                span.set_attribute("admin.events_collected", True)

                # Comprehensive audit logging
                await self.audit_logger.log(
                    action=AuditActionEnum.RESTORE,
                    target_type=AuditTargetTypeEnum.ADMIN_USER,
                    resource_id=str(updated_admin.id),
                    details={
                        "action": "restored",
                        "actor_id": current_admin.id,
                        "target_role": admin.role.value,
                        "previous_state": "deleted",
                        "new_state": "active",
                        "trace_id": format(span.get_span_context().trace_id, "032x")
                        if span.get_span_context().is_valid
                        else "0" * 32,
                        "span_id": format(span.get_span_context().span_id, "016x")
                        if span.get_span_context().is_valid
                        else "0" * 16,
                    },
                )

                # Security logging for successful restore
                await self.security_logger.log_security_event(
                    event_type="admin_restored_successfully",
                    severity="medium",
                    details={
                        "actor_id": current_admin.id,
                        "target_admin_id": admin_id,
                        "target_role": admin.role.value,
                        "trace_id": format(span.get_span_context().trace_id, "032x")
                        if span.get_span_context().is_valid
                        else "0" * 32,
                    },
                )

                # Application logging
                self.logger.info(
                    f"Admin user restored: {admin_id} by {current_admin.id}",
                    extra={
                        "actor_id": current_admin.id,
                        "target_admin_id": admin_id,
                        "target_role": admin.role.value,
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
                    trace.Status(trace.StatusCode.OK, "Admin restored successfully")
                )
                return updated_admin
