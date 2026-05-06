"""Audit event handler that wraps existing audit logger functionality."""

from __future__ import annotations

from app.domain.shared.events import DomainEvent
from app.infrastructure.events.context import EventContext, EventResult
from app.infrastructure.events.handlers.base import BaseEventHandler
from app.infrastructure.services.audit_logger import AuditLogger


class AuditEventHandler(BaseEventHandler):
    """Event handler for audit logging."""

    def __init__(self, audit_logger: AuditLogger | None = None, **kwargs):
        super().__init__(name="AuditEventHandler", **kwargs)
        self._audit_logger = audit_logger or AuditLogger()

    async def can_handle(self, event: DomainEvent) -> bool:
        """Check if event is an audit event."""
        if not await super().can_handle(event):
            return False

        # Check if event has audit event structure
        return (
            hasattr(event, "actor_admin_id")
            or hasattr(event, "actor_org_user_id")
            or hasattr(event, "action")
        )

    async def handle(self, event: DomainEvent, context: EventContext) -> EventResult:
        """Handle audit event by persisting to audit log."""
        try:
            # Use existing audit logger to persist the event
            await self._audit_logger.persist(context.session, [event])

            return EventResult.success(
                handler_name=self.name,
                message=f"Audit event {event.__class__.__name__} logged successfully",
            )

        except Exception as e:
            return EventResult.failure(
                handler_name=self.name,
                error=e,
                message=f"Failed to log audit event: {str(e)}",
            )
