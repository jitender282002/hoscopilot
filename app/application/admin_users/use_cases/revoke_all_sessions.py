from __future__ import annotations

from datetime import datetime
from typing import Optional, Any, Dict

from opentelemetry.trace.status import Status, StatusCode

from app.application.admin_users.dto.request.auth import RevokeAllSessionsDTO
from app.domain.admin_users.entities import AdminUser
from app.domain.admin_users.events import event_session_revoked
from app.domain.admin_users.exceptions import (
    AdminNotFoundError,
    AdminPermissionDeniedError,
)
from app.domain.admin_users.interfaces import AdminUserRepository
from app.domain.enums import AdminRoleEnum
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork


class RevokeAllSessions:
    """
    Use case for revoking all active sessions for a user.

    Handles:
    - Permission validation
    - Session revocation
    - Token invalidation
    - Audit logging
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
        target_admin_id: int,
        payload: RevokeAllSessionsDTO,
        current_admin: Optional[AdminUser] = None,
    ) -> Dict[str, Any]:
        """
        Revoke all active sessions for the specified user with comprehensive observability.

        Args:
            target_admin_id: ID of the admin whose sessions to revoke
            payload: Revocation details including options
            current_admin: Admin performing the revocation

        Returns:
            Dict with status and message of the operation

        Raises:
            AdminNotFoundError: If target admin is not found
            AdminPermissionDeniedError: If current admin is not authorized
        """
        with self.tracer.start_as_current_span(
            "admin_users.revoke_all_sessions"
        ) as span:
            # Set span attributes
            span.set_attributes(
                {
                    "admin.target_id": target_admin_id,
                    "admin.actor_id": str(current_admin.id) if current_admin else None,
                    "admin.revoke_all_sessions": True,
                    "admin.include_current_session": payload.include_current_session,
                }
            )

            try:
                # Log the start of the operation
                self.logger.info(
                    "Starting session revocation",
                    extra={
                        "target_admin_id": target_admin_id,
                        "actor_id": str(current_admin.id) if current_admin else None,
                        "include_current_session": payload.include_current_session,
                        "trace_id": format(span.get_span_context().trace_id, "032x")
                        if span.get_span_context().is_valid
                        else "0" * 32,
                        "span_id": format(span.get_span_context().span_id, "016x")
                        if span.get_span_context().is_valid
                        else "0" * 16,
                        "timestamp": datetime.now().isoformat(),
                    },
                )

                async with self._unit_of_work as uow:
                    # 1. Get target admin
                    target_admin = await self.repository.get_by_id(target_admin_id)
                    if not target_admin:
                        error_msg = f"Target admin not found: {target_admin_id}"
                        span.set_status(Status(StatusCode.ERROR, error_msg))
                        await self.security_logger.log_security_event(
                            event_type="admin_revoke_sessions_not_found",
                            severity="medium",
                            details={
                                "target_admin_id": target_admin_id,
                                "actor_id": str(current_admin.id)
                                if current_admin
                                else None,
                                "trace_id": format(
                                    span.get_span_context().trace_id, "032x"
                                )
                                if span.get_span_context().is_valid
                                else "0" * 32,
                                "error": error_msg,
                            },
                        )
                        raise AdminNotFoundError(admin_id=target_admin_id)

                    # Set additional span attributes after finding the admin
                    span.set_attributes(
                        {
                            "admin.target_email": target_admin.email,
                            "admin.target_is_active": target_admin.is_active,
                        }
                    )

                    # 2. Verify permissions and get actor_id
                    if not current_admin:
                        error_msg = "Authentication required for session revocation"
                        span.set_status(Status(StatusCode.ERROR, error_msg))
                        await self.security_logger.log_security_event(
                            event_type="admin_revoke_sessions_unauthorized",
                            severity="high",
                            details={
                                "target_admin_id": target_admin_id,
                                "trace_id": format(
                                    span.get_span_context().trace_id, "032x"
                                )
                                if span.get_span_context().is_valid
                                else "0" * 32,
                                "error": error_msg,
                            },
                        )
                        raise AdminPermissionDeniedError(
                            reason=error_msg,
                        )

                    # 3. Check permissions - only superadmins can revoke sessions for other admins
                    if current_admin.id != target_admin_id:
                        if current_admin.role != AdminRoleEnum.SUPERADMIN:
                            error_msg = f"Insufficient permissions to revoke sessions for admin {target_admin_id}"
                            span.set_status(Status(StatusCode.ERROR, error_msg))
                            await self.security_logger.log_security_event(
                                event_type="admin_revoke_sessions_forbidden",
                                severity="high",
                                details={
                                    "target_admin_id": target_admin_id,
                                    "actor_id": str(current_admin.id),
                                    "actor_role": current_admin.role.value,
                                    "trace_id": format(
                                        span.get_span_context().trace_id, "032x"
                                    )
                                    if span.get_span_context().is_valid
                                    else "0" * 32,
                                    "error": error_msg,
                                },
                            )
                        raise AdminPermissionDeniedError(
                            reason=error_msg,
                        )

                    # 4. Revoke all active sessions
                    result = await self.repository.revoke_all_sessions(
                        user_id=target_admin_id,
                        exclude_current=not payload.include_current_session,
                    )

                    if not result or result.get("revoked_count", 0) == 0:
                        span.add_event("No active sessions to revoke")
                        self.logger.warning(
                            "No active sessions to revoke",
                            extra={
                                "target_admin_id": target_admin_id,
                                "actor_id": str(current_admin.id),
                                "trace_id": format(
                                    span.get_span_context().trace_id, "032x"
                                )
                                if span.get_span_context().is_valid
                                else "0" * 32,
                            },
                        )
                        return {
                            "status": "success",
                            "message": "No active sessions to revoke",
                            "revoked_count": 0,
                        }

                    # 5. Create audit event for session revocation
                    revoke_event = event_session_revoked(
                        user=target_admin,
                        actor_id=current_admin.id,
                        revoke_all=True,
                        revoked_sessions_count=result.get("revoked_count", 1),
                    )
                    uow.collect([revoke_event])

                    # 6. Log the successful revocation
                    await self.audit_logger.log(
                        action=AuditActionEnum.SESSION_REVOKED,
                        target_type=AuditTargetTypeEnum.ADMIN_USER,
                        resource_id=str(target_admin_id),
                        details={
                            "actor_id": str(current_admin.id),
                            "target_admin_id": str(target_admin_id),
                            "revoked_sessions_count": result.get("revoked_count", 1),
                            "include_current_session": payload.include_current_session,
                            "trace_id": format(span.get_span_context().trace_id, "032x")
                            if span.get_span_context().is_valid
                            else "0" * 32,
                            "span_id": format(span.get_span_context().span_id, "016x")
                            if span.get_span_context().is_valid
                            else "0" * 16,
                        },
                    )
                    # 7. Collect events (commit happens automatically on context exit)
                    span.set_attribute("admin.events_collected", True)

                    # 8. Log success
                    self.logger.info(
                        "Successfully revoked all sessions",
                        extra={
                            "target_admin_id": target_admin_id,
                            "actor_id": str(current_admin.id),
                            "revoked_sessions_count": result.get("revoked_count", 1),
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
                        Status(StatusCode.OK, "Sessions revoked successfully")
                    )
                    return {
                        "status": "success",
                        "message": "All active sessions have been revoked",
                        "revoked_count": result.get("revoked_count", 1),
                    }

            except Exception as e:
                error_msg = f"Failed to revoke sessions: {str(e)}"
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, error_msg))
                self.logger.error(
                    error_msg,
                    extra={
                        "target_admin_id": target_admin_id,
                        "actor_id": str(current_admin.id) if current_admin else None,
                        "trace_id": format(span.get_span_context().trace_id, "032x")
                        if span.get_span_context().is_valid
                        else "0" * 32,
                        "error": str(e),
                        "error_type": type(e).__name__,
                        "timestamp": datetime.now().isoformat(),
                    },
                    exc_info=True,
                )
                raise
