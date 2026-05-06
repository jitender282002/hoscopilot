"""Use case for activating admin users."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

import opentelemetry.trace as trace

from app.application.admin_users.dto.request import ActivateUserDTO
from app.application.admin_users.dto.response.admin import AdminResponseDTO
from app.domain.admin_users.entities import AdminUser
from app.domain.admin_users.exceptions import (
    AdminNotFoundError,
    AdminPermissionDeniedError,
)
from app.domain.admin_users.interfaces import AdminUserRepository
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork


class ActivateUser:
    """
    Use case to activate an admin account.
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
        self._repository = repository
        self._unit_of_work = unit_of_work
        self.logger = logger
        self.tracer = tracer
        self.security_logger = security_logger
        self.audit_logger = audit_logger

    async def execute(
        self,
        admin_id: int,
        payload: ActivateUserDTO,
        current_admin: Optional[AdminUser] = None,
    ) -> AdminResponseDTO:
        """Activate an admin user account."""
        with self.tracer.start_as_current_span("admin_users.activate") as span:
            span.set_attributes(
                {
                    "admin.target_id": admin_id,
                    "admin.actor_id": str(current_admin.id) if current_admin else None,
                    "admin.reason": payload.reason or "",
                }
            )

            async with self._unit_of_work as uow:
                user = await self._repository.get_by_id(admin_id)
                if not user:
                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, "Admin not found")
                    )
                    await self.security_logger.log_security_event(
                        event_type="admin_activate_not_found",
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
                        "admin.target_active": user.is_active,
                        "admin.target_role": user.role.value,
                    }
                )

                # Check if user is deleted - must restore first
                if user.is_deleted:
                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, "Admin is deleted")
                    )
                    await self.security_logger.log_security_event(
                        event_type="admin_activate_deleted_attempt",
                        severity="high",
                        details={
                            "target_admin_id": admin_id,
                            "actor_id": current_admin.id if current_admin else None,
                            "trace_id": format(span.get_span_context().trace_id, "032x")
                            if span.get_span_context().is_valid
                            else "0" * 32,
                        },
                    )
                    raise AdminPermissionDeniedError(
                        reason=f"Admin {admin_id} is deleted and cannot be activated",
                    )

                # Check if user is already active
                if user.is_active:
                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, "Admin already active")
                    )
                    await self.security_logger.log_security_event(
                        event_type="admin_activate_already_active",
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
                        reason=f"Admin {admin_id} is already active",
                    )

                # Validate actor - prevent self-activation
                if not current_admin:
                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, "Authentication required")
                    )
                    await self.security_logger.log_security_event(
                        event_type="admin_activate_unauthenticated",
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

                if current_admin.id == admin_id:
                    span.set_status(
                        trace.Status(
                            trace.StatusCode.ERROR, "Self-activation attempted"
                        )
                    )
                    await self.security_logger.log_security_event(
                        event_type="admin_activate_self_attempt",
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
                        reason="Users cannot activate their own accounts",
                    )

                # Verify actor is active
                if not current_admin.is_active:
                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, "Actor not active")
                    )
                    await self.security_logger.log_security_event(
                        event_type="admin_activate_inactive_actor",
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

                # Activate the user
                span.set_attribute("admin.activation_started", True)
                user, event = user.activate(current_admin.id)
                span.set_attribute(
                    "admin.activation_timestamp", user.updated_at.isoformat()
                )

                await self._repository.save(user)
                span.set_attribute("admin.changes_saved", True)

                uow.collect([event])
                span.set_attribute("admin.events_collected", True)

                # Comprehensive audit logging
                await self.audit_logger.log(
                    action=AuditActionEnum.UPDATE,
                    target_type=AuditTargetTypeEnum.ADMIN_USER,
                    resource_id=str(user.id),
                    details={
                        "action": "activated",
                        "actor_id": current_admin.id,
                        "target_role": user.role.value,
                        "reason": payload.reason,
                        "previous_state": "inactive",
                        "new_state": "active",
                        "trace_id": format(span.get_span_context().trace_id, "032x")
                        if span.get_span_context().is_valid
                        else "0" * 32,
                        "span_id": format(span.get_span_context().span_id, "016x")
                        if span.get_span_context().is_valid
                        else "0" * 16,
                    },
                )

                # Security logging for successful activation
                await self.security_logger.log_security_event(
                    event_type="admin_activated_successfully",
                    severity="medium",
                    details={
                        "actor_id": current_admin.id,
                        "target_admin_id": admin_id,
                        "target_role": user.role.value,
                        "reason": payload.reason,
                        "trace_id": format(span.get_span_context().trace_id, "032x")
                        if span.get_span_context().is_valid
                        else "0" * 32,
                    },
                )

                # Application logging
                self.logger.info(
                    f"Admin user activated: {admin_id} by {current_admin.id}",
                    extra={
                        "actor_id": current_admin.id,
                        "target_admin_id": admin_id,
                        "target_role": user.role.value,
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
                    trace.Status(trace.StatusCode.OK, "Admin activated successfully")
                )
                return AdminResponseDTO.model_validate(user, from_attributes=True)
