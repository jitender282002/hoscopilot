from __future__ import annotations

from typing import Any, Optional

import opentelemetry.trace as trace

from app.application.admin_users.dto.response.admin import AdminResponseDTO
from app.domain.admin_users.entities import AdminUser
from app.domain.admin_users.exceptions import (
    AdminNotFoundError,
    AdminPermissionDeniedError,
    AdminDomainError,
)
from app.domain.admin_users.interfaces import AdminUserRepository
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from datetime import datetime

tracer = trace.get_tracer(__name__)


class DeleteAdminUseCase:
    """
    Elite Soft-Delete Admin Use Case – 2025 Gold Standard

    - Never hard-deletes
    - Uses domain method `soft_delete()` → immutable, pure
    - Records who deleted (audit trail)
    - Prevents self-deletion
    - Returns final state as DTO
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
        self.unit_of_work = unit_of_work
        self.logger = logger
        self.tracer = tracer
        self.security_logger = security_logger
        self.audit_logger = audit_logger

    async def execute(
        self,
        admin_id: int,
        *,
        deleted_by: Optional[AdminUser] = None,
    ) -> AdminResponseDTO:
        """
        Soft-deletes an admin_users (superadmin only)
        Cannot delete self
        """
        # Start trace
        with self.tracer.start_as_current_span("admin_users.soft_delete") as span:
            span.set_attributes(
                {
                    "admin.target_id": admin_id,
                    "admin.actor_id": str(deleted_by.id) if deleted_by else None,
                }
            )

            if deleted_by and admin_id == deleted_by.id:
                span.set_status(
                    trace.Status(trace.StatusCode.ERROR, "Self-delete attempted")
                )
                await self.security_logger.log_security_event(
                    event_type="admin_soft_delete_self_attempt",
                    severity="critical",
                    details={
                        "actor_id": deleted_by.id,
                        "target_admin_id": admin_id,
                        "trace_id": format(span.get_span_context().trace_id, "032x")
                        if span.get_span_context().is_valid
                        else "0" * 32,
                    },
                )
                raise AdminPermissionDeniedError("You cannot delete your own account")

            async with self.unit_of_work as uow:
                # 1. Fetch target admin_users (must exist and not already deleted)
                target_admin = await self.repository.get_by_id_including_deleted(
                    admin_id
                )

                if not target_admin:
                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, "Admin not found")
                    )
                    await self.security_logger.log_security_event(
                        event_type="admin_soft_delete_not_found",
                        severity="medium",
                        details={
                            "target_admin_id": admin_id,
                            "actor_id": deleted_by.id if deleted_by else None,
                            "trace_id": format(span.get_span_context().trace_id, "032x")
                            if span.get_span_context().is_valid
                            else "0" * 32,
                        },
                    )
                    raise AdminNotFoundError(admin_id=admin_id)

                span.set_attributes(
                    {
                        "admin.target_found": True,
                        "admin.target_role": target_admin.role.value,
                        "admin.target_active": target_admin.is_active,
                        "admin.target_deleted": target_admin.is_deleted,
                    }
                )

                if target_admin.is_deleted:
                    # Idempotency or Error? Usually idempotent is better, but existing logic raised error.
                    # We'll stick to error to be explicit, but log it.
                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, "Already deleted")
                    )
                    raise AdminDomainError("Admin already deleted", http_status=409)

                # 3. Apply soft-delete via pure domain method
                actor_id = deleted_by.id if deleted_by else None
                deleted_admin, event = target_admin.soft_delete(actor_id=actor_id)

                # 4. Persist via repository
                await self.repository.update(user=deleted_admin)

                # 5. Collect event (commit happens automatically on context exit)
                uow.collect([event])

                # 6. Audit Logging
                if self.audit_logger and deleted_by:
                    await self.audit_logger.log(
                        action=AuditActionEnum.DELETE,
                        target_type=AuditTargetTypeEnum.ADMIN_USER,
                        resource_id=str(deleted_admin.id),
                        details={
                            "action": "soft_deleted",
                            "actor_id": deleted_by.id,
                            "target_role": target_admin.role.value,
                            "trace_id": format(span.get_span_context().trace_id, "032x")
                            if span.get_span_context().is_valid
                            else "0" * 32,
                        },
                    )

                # 7. Security Logging
                await self.security_logger.log_security_event(
                    event_type="admin_soft_deleted_successfully",
                    severity="high",
                    details={
                        "actor_id": deleted_by.id if deleted_by else None,
                        "target_admin_id": admin_id,
                        "trace_id": format(span.get_span_context().trace_id, "032x")
                        if span.get_span_context().is_valid
                        else "0" * 32,
                    },
                )

                # 8. App Logging
                self.logger.info(
                    f"Admin user soft-deleted: {admin_id} by {actor_id}",
                    extra={
                        "actor_id": actor_id,
                        "target_admin_id": admin_id,
                        "timestamp": datetime.now().isoformat(),
                    },
                )

                # 4. Return final state
                return AdminResponseDTO.model_validate(
                    deleted_admin, from_attributes=True
                )
