from __future__ import annotations

from typing import Dict, Any, List


# Placeholder IntegrationsService — query integration records, check connectivity
class IntegrationsService:
    """Report third-party integration statuses and basic troubleshooting actions."""

    def __init__(self, session_factory) -> None:
        self.session_factory = session_factory

    async def list_integrations(self) -> List[Dict[str, Any]]:
        """
        Return a list of integrations with status (connected/disconnected/error).
        Real implementation should query integration table and optionally run a health check.
        """
        try:
            # Placeholder static data for wiring
            return [
                {
                    "id": "ehr_aprima",
                    "name": "Aprima EHR",
                    "status": "connected",
                    "last_checked": "2025-12-06T11:55:00Z",
                },
                {
                    "id": "ses_email",
                    "name": "AWS SES",
                    "status": "connected",
                    "last_checked": "2025-12-06T11:50:00Z",
                },
                {
                    "id": "qdrant",
                    "name": "Qdrant",
                    "status": "disconnected",
                    "last_checked": None,
                },
            ]
        except Exception as e:
            return [{"error": str(e)}]
