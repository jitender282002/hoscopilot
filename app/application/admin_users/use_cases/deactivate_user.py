from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

import opentelemetry.trace as trace

from app.application.admin_users.dto.request.auth import DeactivateUserDTO
from app.application.admin_users.dto.response.admin import AdminResponseDTO
from app.domain.admin_users.entities import AdminUser
from app.domain.admin_users.exceptions import (
    AdminNotFoundError,
    AdminPermissionDeniedError,
)
from app.domain.admin_users.interfaces import AdminUserRepository
from app.domain.enums import AdminRoleEnum
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork


class DeactivateAdminUserUseCase:
    """
    Use case for deactivating an admin user account.

    Handles:
    - Permission validation
    - Account deactivation
    - Preventing deactivation of the last superadmin
    - Audit logging
    Clean architecture–compliant:
    - No importing presentation DTOs
    - Returns plain dict (presentation handles serialization)
    - Domain entities remain immutable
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
        payload: DeactivateUserDTO,
        current_admin: Optional[AdminUser] = None,
    ) -> AdminResponseDTO:
        """
        Deactivate an admin user account.
        """
        with self.tracer.start_as_current_span("admin_users.deactivate") as span:
            span.set_attributes(
                {
                    "admin.target_id": admin_id,
                    "admin.actor_id": str(current_admin.id) if current_admin else None,
                    "admin.reason": payload.reason or "",
                }
            )

            async with self._unit_of_work as uow:
                # 1. Get the target admin
                target_admin = await self.repository.get_by_id(admin_id)
                if not target_admin:
                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, "Admin not found")
                    )
                    await self.security_logger.log_security_event(
                        event_type="admin_deactivate_not_found",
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
                        "admin.target_active": target_admin.is_active,
                        "admin.target_role": target_admin.role.value,
                    }
                )

                if not target_admin.is_active:
                    span.set_status(
                        trace.Status(
                            trace.StatusCode.ERROR, "Admin already deactivated"
                        )
                    )
                    await self.security_logger.log_security_event(
                        event_type="admin_deactivate_already_inactive",
                        severity="low",
                        details={
                            "target_admin_id": admin_id,
                            "actor_id": current_admin.id if current_admin else None,
                            "trace_id": format(span.get_span_context().trace_id, "032x")
                            if span.get_span_context().is_valid
                            else "0" * 32,
                        },
                    )
                    raise AdminPermissionDeniedError(
                        reason=f"Admin {admin_id} is already deactivated",
                    )

            # 2. Validate actor - prevent self-deactivation
            if not current_admin:
                span.set_status(
                    trace.Status(trace.StatusCode.ERROR, "Authentication required")
                )
                await self.security_logger.log_security_event(
                    event_type="admin_deactivate_unauthenticated",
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

            span.set_attribute("admin.authenticated", True)
            span.set_attribute("admin.actor_active", current_admin.is_active)
            span.set_attribute("admin.actor_role", current_admin.role.value)

            if current_admin.id == admin_id:
                span.set_status(
                    trace.Status(trace.StatusCode.ERROR, "Self-deactivation attempted")
                )
                await self.security_logger.log_security_event(
                    event_type="admin_deactivate_self_attempt",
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
                    reason="Users cannot deactivate their own accounts",
                )

            # 3. Verify actor is active
            if not current_admin.is_active:
                span.set_status(
                    trace.Status(trace.StatusCode.ERROR, "Actor not active")
                )
                await self.security_logger.log_security_event(
                    event_type="admin_deactivate_inactive_actor",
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

            # 4. Check if trying to deactivate the last superadmin
            if target_admin.role == AdminRoleEnum.SUPERADMIN:
                span.set_attribute("admin.target_is_superadmin", True)
                superadmin_count = await self.repository.count_admins_by_role(
                    target_admin.role
                )
                span.set_attribute("admin.superadmin_count", superadmin_count)

                if superadmin_count <= 1:
                    span.set_status(
                        trace.Status(
                            trace.StatusCode.ERROR, "Last superadmin protection"
                        )
                    )
                    await self.security_logger.log_security_event(
                        event_type="admin_deactivate_last_superadmin_attempt",
                        severity="critical",
                        details={
                            "actor_id": current_admin.id,
                            "target_admin_id": admin_id,
                            "superadmin_count": superadmin_count,
                            "trace_id": format(span.get_span_context().trace_id, "032x")
                            if span.get_span_context().is_valid
                            else "0" * 32,
                        },
                    )
                    raise AdminPermissionDeniedError(
                        reason="Cannot deactivate the last superadmin in the system",
                    )

            # 5. Deactivate the admin through domain entity
            span.set_attribute("admin.deactivation_started", True)
            deactivated_admin, event = target_admin.deactivate(current_admin.id)
            span.set_attribute(
                "admin.deactivation_timestamp", deactivated_admin.updated_at.isoformat()
            )

            # 6. Save changes
            await self.repository.save(deactivated_admin)
            span.set_attribute("admin.changes_saved", True)

            # 7. Collect events (commit happens automatically on context exit)
            uow.collect([event])
            span.set_attribute("admin.events_collected", True)

            # 8. Log comprehensive audit trail
            await self.audit_logger.log(
                action=AuditActionEnum.UPDATE,
                target_type=AuditTargetTypeEnum.ADMIN_USER,
                resource_id=str(deactivated_admin.id),
                details={
                    "action": "deactivated",
                    "actor_id": current_admin.id,
                    "target_role": target_admin.role.value,
                    "reason": payload.reason,
                    "previous_state": "active",
                    "new_state": "inactive",
                    "trace_id": format(span.get_span_context().trace_id, "032x")
                    if span.get_span_context().is_valid
                    else "0" * 32,
                    "span_id": format(span.get_span_context().span_id, "016x")
                    if span.get_span_context().is_valid
                    else "0" * 16,
                },
            )

            # 9. Security logging for successful deactivation
            await self.security_logger.log_security_event(
                event_type="admin_deactivated_successfully",
                severity="medium",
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

            # 10. Application logging
            self.logger.info(
                f"Admin user deactivated: {admin_id} by {current_admin.id}",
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
                trace.Status(trace.StatusCode.OK, "Admin deactivated successfully")
            )

            # 11. Return response DTO
            return AdminResponseDTO.model_validate(
                deactivated_admin, from_attributes=True
            )
