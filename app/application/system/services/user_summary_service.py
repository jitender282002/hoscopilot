from __future__ import annotations

from typing import Dict, Any, Optional


# Placeholder user summary service. Use UnitOfWork or repo in production.
class UserSummaryService:
    """Provide user counts, recent logins and simple trends."""

    def __init__(self, uow_factory) -> None:
        """
        uow_factory: callable returning UnitOfWork or session; keeps DI-friendly signature
        """
        self.uow_factory = uow_factory

    async def get_summary(self, status_filter: Optional[str] = None) -> Dict[str, Any]:
        """
        Return: { total_active, recent_logins: [...], by_status: {active: n, inactive: n, pending: n} }
        This is a simple placeholder; implement DB queries in the UoW.
        """
        # Use a UnitOfWork to query repositories (pseudo-code)
        try:
            uow = self.uow_factory()
            # Real implementation: await uow.__aenter__() ... queries ...
            # For now return mock data to wire APIs
            return {
                "total_active": 1234,
                "recent_logins": [
                    {
                        "user_id": 1,
                        "email": "alice@example.com",
                        "at": "2025-12-06T12:00:00Z",
                    },
                ],
                "by_status": {"active": 1234, "inactive": 45, "pending": 12},
                "filter": status_filter,
            }
        except Exception as e:
            return {"error": str(e)}
