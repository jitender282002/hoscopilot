import logging
from typing import Any, Dict


class SecurityLoggerAdapter:
    """Adapter to provide log_security_event interface using standard logger.

    This satisfies the security_logger dependency required by AdminUsersContainer.
    """

    def __init__(self, logger: logging.Logger):
        self.logger = logger

    async def log_security_event(self, event_type: str, severity: str, details: Dict[str, Any]) -> None:
        """Log a security event."""
        self.logger.info(
            f"SECURITY_EVENT: {event_type} | Severity: {severity}",
            extra={
                "security_event_type": event_type,
                "security_severity": severity,
                "security_details": details
            }
        )
