"""Security event handler."""
from __future__ import annotations

import logging
from typing import Optional

from app.domain.admin_users.events import (
    AdminUserLogin,
    AdminUserLoginFailed,
    AdminUserPasswordChanged,
    AdminUserPasswordResetRequested,
    AdminUserPasswordResetCompleted,
    AdminUserPasswordResetFailed,
    AdminUserSessionRevoked,
)
from app.domain.security_logs.entities import SecurityLog, SecurityEventType
from app.domain.security_logs.interfaces import SecurityLogsRepositoryInterface
from app.domain.shared.events import DomainEvent
from app.infrastructure.events.context import EventContext, EventResult
from app.infrastructure.events.handlers.base import BaseEventHandler

logger = logging.getLogger(__name__)


class SecurityEventHandler(BaseEventHandler):
    """Event handler for security logging."""

    def __init__(
        self,
        security_logs_repository: SecurityLogsRepositoryInterface,
        **kwargs
    ):
        super().__init__(name="SecurityEventHandler", **kwargs)
        self._repository = security_logs_repository

    async def can_handle(self, event: DomainEvent) -> bool:
        """Check if event is a security event."""
        if not await super().can_handle(event):
            return False

        # explicit allow list of security events
        return isinstance(event, (
            AdminUserLogin,
            AdminUserLoginFailed,
            AdminUserPasswordChanged,
            AdminUserPasswordResetRequested,
            AdminUserPasswordResetCompleted,
            AdminUserPasswordResetFailed,
            AdminUserSessionRevoked,
        ))

    async def handle(self, event: DomainEvent, context: EventContext) -> EventResult:
        """Handle security event by persisting to security log."""
        try:
            security_log = self._map_to_security_log(event)
            if security_log:
                # We use the session from the repository, but here we might need to be careful about transaction context.
                # If repository uses a session factory, it creates a new session.
                # If we want to participate in the same transaction, we might need to pass the session.
                # However, SecurityLogsRepositoryImpl.create() uses its own session factory context manager!
                # This means it will commit independently. This is actually GOOD for security logs (log even if main tx fails?).
                # But if main tx fails, do we want to log success?
                # For "Login Success", if the transaction commits, the event is published.
                # If we use a separate transaction here, it's fine.
                await self._repository.create(security_log)

            return EventResult.success(
                handler_name=self.name,
                message=f"Security event {event.__class__.__name__} logged successfully",
            )

        except Exception as e:
            logger.exception(f"Failed to log security event: {e}")
            return EventResult.failure(
                handler_name=self.name,
                error=e,
                message=f"Failed to log security event: {str(e)}",
            )

    def _map_to_security_log(self, event: DomainEvent) -> Optional[SecurityLog]:
        """Map domain event to SecurityLog entity."""

        # Common fields
        admin_id = getattr(event, "actor_admin_id", None)
        # For login, actor might be the user itself (target_id)
        if isinstance(event, (AdminUserLogin, AdminUserLoginFailed)):
             # target_id is usually stringified int for admin
             if not admin_id and hasattr(event, "target_id") and event.target_id and event.target_id.isdigit():
                 admin_id = int(event.target_id)

        ip_address = getattr(event, "ip_address", None)
        user_agent = getattr(event, "user_agent", None)

        if isinstance(event, AdminUserLogin):
            return SecurityLog(
                event_type=SecurityEventType.LOGIN_ATTEMPT,
                description=f"Admin user {admin_id} logged in successfully",
                admin_id=admin_id,
                ip_address=ip_address,
                user_agent=user_agent,
                status="success",
                severity="info",
                event_metadata=event.new_data
            )

        if isinstance(event, AdminUserLoginFailed):
            # For failed login, target_id might be email if user not found, strict mapping handled safely
            description = f"Login failed for {event.target_id}"
            reason = getattr(event, "failure_reason", "Unknown")
            return SecurityLog(
                event_type=SecurityEventType.LOGIN_ATTEMPT,
                description=f"{description}: {reason}",
                admin_id=None, # User not authenticated
                ip_address=ip_address,
                user_agent=user_agent,
                status="failed",
                severity="warning",
                event_metadata={"reason": reason, "email": event.target_id}
            )

        if isinstance(event, AdminUserPasswordChanged):
             return SecurityLog(
                event_type=SecurityEventType.PASSWORD_CHANGE,
                description=f"Password changed for admin {admin_id}",
                admin_id=admin_id,
                status="success",
                severity="info"
            )

        if isinstance(event, AdminUserPasswordResetRequested):
             return SecurityLog(
                event_type=SecurityEventType.PASSWORD_CHANGE,
                description=f"Password reset requested for admin {admin_id}",
                admin_id=admin_id,
                ip_address=ip_address,
                user_agent=user_agent,
                status="success",
                severity="info"
            )

        if isinstance(event, AdminUserPasswordResetCompleted):
             return SecurityLog(
                event_type=SecurityEventType.PASSWORD_CHANGE,
                description=f"Password reset completed for admin {admin_id}",
                admin_id=admin_id,
                ip_address=ip_address,
                user_agent=user_agent,
                status="success",
                severity="info"
            )

        if isinstance(event, AdminUserPasswordResetFailed):
             reason = getattr(event, "failure_reason", "Unknown")
             return SecurityLog(
                event_type=SecurityEventType.PASSWORD_CHANGE,
                description=f"Password reset failed for admin {admin_id}",
                admin_id=admin_id,
                ip_address=ip_address,
                user_agent=user_agent,
                status="failed",
                severity="warning",
                event_metadata={"reason": reason}
            )


        if isinstance(event, AdminUserRoleChanged):
             return SecurityLog(
                event_type=SecurityEventType.ROLE_CHANGE,
                description=f"Role changed for admin {admin_id} to {event.new_role.value if event.new_role else 'unknown'}",
                admin_id=admin_id,
                status="success",
                severity="warning"
            )

        if isinstance(event, AdminUserActivated):
             return SecurityLog(
                event_type=SecurityEventType.ACCOUNT_UNLOCKED,
                description=f"Account activated for admin {admin_id}",
                admin_id=admin_id,
                status="success",
                severity="info"
            )

        if isinstance(event, AdminUserDeactivated):
             return SecurityLog(
                event_type=SecurityEventType.ACCOUNT_LOCKED,
                description=f"Account deactivated for admin {admin_id}",
                admin_id=admin_id,
                status="success",
                severity="warning"
            )

        if isinstance(event, AdminUserSessionRevoked):
             count = event.revoked_sessions_count or "all"
             return SecurityLog(
                event_type=SecurityEventType.LOGOUT,
                description=f"Revoked {count} sessions for admin {admin_id}",
                admin_id=admin_id,
                status="success",
                severity="info"
            )

        return None
