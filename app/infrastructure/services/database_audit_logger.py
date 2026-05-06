import logging
from typing import Any, Dict, Optional

from app.application.audit.logs.use_cases.create_audit_log import CreateAuditLogUseCase


class DatabaseAuditLogger:
    """Audit logger implementation that persists to the database.
    
    Uses CreateAuditLogUseCase to create audit log entries.
    Logging to stdout/file is handled by the UseCase's internal logging or can be added here.
    """

    def __init__(
        self, 
        create_audit_log: CreateAuditLogUseCase,
        logger: logging.Logger
    ):
        self.create_audit_log = create_audit_log
        self.logger = logger

    async def log_event(self, event_type: str, user_id: str, details: Dict[str, Any]) -> None:
        """Log an audit event to the database.
        
        Args:
            event_type: The type of event (e.g. 'admin_login')
            user_id: The ID of the user performing the action (actor)
            details: Dictionary containing audit details. 
                     MUST contain 'action' and 'target_type'.
        """
        try:
            # Map parameters to create_audit_log input
            # We expect 'details' to contain the necessary fields for AuditLog
            # If not, we try to infer or fallback
            
            action = details.get("action", event_type)
            target_type = details.get("target_type", "system")
            
            # Handle enum values - convert to string if needed
            if hasattr(action, 'value'):
                action = action.value
            if hasattr(target_type, 'value'):
                target_type = target_type.value
            target_id = details.get("resource_id") or details.get("target_id", "unknown")
            
            # Determine actor type and ID
            # This is a bit simplistic, might need refinement based on user_id format
            actor_admin_id = None
            actor_org_user_id = None
            
            # Heuristic: if params have explicit actor ids, use them
            if "actor_admin_id" in details:
                actor_admin_id = details["actor_admin_id"]
            elif "actor_org_user_id" in details:
                actor_org_user_id = details["actor_org_user_id"]
            else:
                # Try to parse user_id if it's an int, assume admin or handle string
                # This depends on how user_id is passed. 
                # System events might have user_id="system"
                if user_id.isdigit():
                    # Defaulting to admin for now if unspecified, or check details
                    # ideally the caller should specify.
                    # reusing logic from simple_audit_logger which doesn't differentiate well
                    actor_admin_id = int(user_id)
            
            organization_id = details.get("organization_id")
            # If no org id, maybe it's a system level event. 
            # But the model seems to require explicit org id or nullable? 
            # Checking CreateAuditLogDTO: organization_id is required: int.
            # We might need a default or extract from context.
            if organization_id is None:
                # Fallback to a default or 0 if allowed?
                # For now let's assume 1 or 0, or check if nullable in DTO.
                # CreateAuditLogDTO says: organization_id: int = Field(..., description="Organization ID context")
                # So it IS required.
                organization_id = 1 # System org?
            
            log_data = {
                "action": action,
                "target_type": target_type,
                "target_id": str(target_id),
                "actor_admin_id": actor_admin_id,
                "actor_org_user_id": actor_org_user_id,
                "organization_id": organization_id,
                "ip_address": details.get("ip_address"),
                "user_agent": details.get("user_agent"),
                "severity": details.get("severity"),
                "details": details,
                "metadata": {
                    "original_event_type": event_type,
                    "raw_user_id": user_id
                }
            }
            
            await self.create_audit_log.execute(log_data)
            
        except Exception as e:
            # Fallback to logger if DB persist fails, to ensure we at least see it
            self.logger.error(
                f"Failed to persist audit log: {str(e)}",
                extra={
                    "event_type": event_type,
                    "user_id": user_id,
                    "details": details,
                    "error": str(e)
                },
                exc_info=True
            )

    async def log(self, action: str, target_type: str, resource_id: str, details: Dict[str, Any]) -> None:
        """Log alias for Use Cases compatibility."""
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

    async def persist(self, session: Any, events: list) -> None:
        """Persist audit events to the database.
        
        This method is called by the AuditEventHandler to persist domain events.
        
        Args:
            session: Database session (not used directly, UoW handles it)
            events: List of domain events to persist
        """
        from app.domain.shared.events import DomainEvent
        
        for event in events:
            if not isinstance(event, DomainEvent):
                continue
                
            # Extract audit information from the event
            event_data = event.model_dump() if hasattr(event, 'model_dump') else vars(event)
            
            action = getattr(event, 'action', None) or event_data.get('action', event.__class__.__name__)
            target_type = getattr(event, 'target_type', None) or event_data.get('target_type', 'system')
            target_id = getattr(event, 'target_id', None) or event_data.get('aggregate_id', 'unknown')
            
            # Handle enum values
            if hasattr(action, 'value'):
                action = action.value
            if hasattr(target_type, 'value'):
                target_type = target_type.value
            
            actor_admin_id = getattr(event, 'actor_admin_id', None)
            actor_org_user_id = getattr(event, 'actor_org_user_id', None)
            organization_id = getattr(event, 'organization_id', None) or 1
            
            await self.log_event(
                event_type=event.__class__.__name__,
                user_id=str(actor_admin_id or actor_org_user_id or 'system'),
                details={
                    "action": action,
                    "target_type": target_type,
                    "target_id": str(target_id),
                    "actor_admin_id": actor_admin_id,
                    "actor_org_user_id": actor_org_user_id,
                    "organization_id": organization_id,
                    "event_data": event_data,
                }
            )
