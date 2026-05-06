import logging
from typing import Any, Dict


class SimpleAuditLogger:
    """A simple audit logger implementation that writes to the standard logger.

    This serves as a robust fallback and default implementation for the AuditLogger protocol.
    """

    def __init__(self, logger: logging.Logger):
        self.logger = logger

    async def log_event(self, event_type: str, user_id: str, details: Dict[str, Any]) -> None:
        """Log an audit event."""
        self.logger.info(
            f"AUDIT_EVENT: {event_type} | Actor: {user_id}",
            extra={
                "audit_event_type": event_type,
                "audit_actor_id": user_id,
                "audit_details": details
            }
        )

    async def log(self, action: str, target_type: str, resource_id: str, details: Dict[str, Any]) -> None:
        """Log an audit event with structured data (alias to log_event for Use Cases)."""
        await self.log_event(
            event_type=f"{target_type.lower()}_{action.lower()}",
            user_id=str(details.get("actor_id", "system")),
            details={
                "action": action,
                "target_type": target_type,
                "resource_id": resource_id,
                **details
            }
        )

    async def persist(self, session: Any, domain_events: list) -> None:
        """Persist domain events to audit log (simple implementation maps to log_event)."""
        for event in domain_events:
            admin_id = getattr(event, "actor_admin_id", None)
            org_user_id = getattr(event, "actor_org_user_id", None)
            user_id = str(admin_id) if admin_id else (str(org_user_id) if org_user_id else "system")
            
            # Extract details safely
            details = {}
            if hasattr(event, "to_dict"):
                details = event.to_dict()
            elif hasattr(event, "new_data") and event.new_data:
                details = event.new_data
            
            await self.log_event(
                event_type=event.__class__.__name__,
                user_id=user_id,
                details=details
            )
