from datetime import datetime, timedelta, timezone
from typing import Dict, List


class UserActivityService:
    """Service for tracking and analyzing user activity."""

    def __init__(self, user_repository=None):
        self.user_repository = user_repository
        self._activity_cache = {}

    async def get_recent_activity(self, hours: int = 24, limit: int = 50) -> List[Dict]:
        """
        Get recent user activity.

        Args:
            hours: Number of hours to look back
            limit: Maximum number of activities to return

        Returns:
            List of activity records with user and timestamp
        """
        # In a real implementation, this would query the database
        # For now, return mock data
        return [
            {
                "user_id": "user1",
                "email": "user1@example.com",
                "action": "login",
                "timestamp": (
                    datetime.now(timezone.utc) - timedelta(minutes=i * 30)
                ).isoformat(),
                "ip_address": f"192.168.1.{i}",
                "user_agent": "Mozilla/5.0",
            }
            for i in range(min(limit, 10))
        ]

    async def get_activity_summary(self, days: int = 7) -> Dict:
        """
        Get summary of user activity over time.

        Args:
            days: Number of days to include in the summary

        Returns:
            Dictionary with activity metrics
        """
        # In a real implementation, this would aggregate from the database
        now = datetime.now(timezone.utc)
        dates = [(now - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(days)]

        return {
            "total_logins": 42,
            "active_users": 5,
            "failed_attempts": 3,
            "by_day": {
                date: {"logins": i % 5, "failed": i % 2}
                for i, date in enumerate(reversed(dates))
            },
        }

    async def get_user_summary(self) -> Dict:
        """
        Get summary of user statistics.

        Returns:
            Dictionary with user counts by status
        """
        if self.user_repository:
            return await self.user_repository.get_user_summary()

        # Fallback mock data
        return {
            "total": 42,
            "active": 35,
            "inactive": 7,
            "pending_verification": 5,
            "recently_active": 12,  # Active in last 24h
        }
