from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import WebSocket

from app.infrastructure.realtime.websocket_manager import websocket_manager


# Controller layer: bridge services to presentation
class DashboardController:
    """Controller for the admin dashboard with real-time updates."""

    def __init__(
        self,
        health_service,
        user_activity_service,
        integration_service,
        cache_ttl: int = 30,  # Cache for 30 seconds
    ):
        self.health_service = health_service
        self.user_activity_service = user_activity_service
        self.integration_service = integration_service
        self.cache_ttl = cache_ttl
        self._cache = {}
        self._last_update = {}

    async def _get_cached_or_fetch(self, key: str, func, *args, **kwargs):
        """Helper to cache results of async functions."""
        current_time = datetime.now(timezone.utc).timestamp()

        if (
            key in self._cache
            and (current_time - self._last_update.get(key, 0)) < self.cache_ttl
        ):
            return self._cache[key]

        result = await func(*args, **kwargs)
        self._cache[key] = result
        self._last_update[key] = current_time
        return result

    async def subscribe_to_updates(self, websocket: WebSocket, channels: list[str]):
        """
        Subscribe a WebSocket to receive real-time updates.

        Args:
            websocket: The WebSocket connection
            channels: List of channels to subscribe to
        """
        tasks = []
        for channel in channels:
            if channel in ["system_health", "user_activity", "integrations"]:
                tasks.append(websocket_manager.subscribe(websocket, channel))

        await asyncio.gather(*tasks, return_exceptions=True)

    async def broadcast_updates(self, channel: str, data: Any):
        """
        Broadcast updates to all connected clients.

        Args:
            channel: The channel to broadcast to
            data: The data to send
        """
        await websocket_manager.broadcast(channel, data)

    async def get_health(self, broadcast: bool = False) -> Dict[str, Any]:
        """Get system health status and metrics, optionally broadcasting updates."""
        health_data = await self._get_cached_or_fetch(
            "system_health", self.health_service.get_health
        )

        if broadcast:
            await self.broadcast_updates(
                "system_health",
                {
                    "status": health_data["status"],
                    "alerts": health_data["alerts"],
                    "summary": health_data["summary"],
                },
            )

        return health_data

    async def get_user_activity(
        self, hours: int = 24, limit: int = 50
    ) -> Dict[str, Any]:
        """Get recent user activity."""
        return await self._get_cached_or_fetch(
            f"user_activity_{hours}_{limit}",
            self.user_activity_service.get_recent_activity,
            hours=hours,
            limit=limit,
        )

    async def get_user_summary(self) -> Dict[str, Any]:
        """Get user statistics summary."""
        return await self._get_cached_or_fetch(
            "user_summary", self.user_activity_service.get_user_summary
        )

    async def get_activity_summary(self, days: int = 7) -> Dict[str, Any]:
        """Get activity trends over time."""
        return await self._get_cached_or_fetch(
            f"activity_summary_{days}",
            self.user_activity_service.get_activity_summary,
            days=days,
        )

    async def get_integration_status(self) -> List[Dict[str, Any]]:
        """Get status of all integrations."""
        return await self._get_cached_or_fetch(
            "integration_status", self.integration_service.list_integrations
        )

    async def get_dashboard_data(self) -> Dict[str, Any]:
        """Get all dashboard data in one request."""
        return {
            "system_health": await self.get_health(),
            "user_summary": await self.get_user_summary(),
            "recent_activity": await self.get_user_activity(limit=10),
            "activity_summary": await self.get_activity_summary(days=7),
            "integrations": await self.get_integration_status(),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    # Legacy methods for backward compatibility
    async def health(self) -> Dict[str, Any]:
        return await self.get_health()

    async def users(self, status: Optional[str] = None) -> Dict[str, Any]:
        return await self.get_user_summary()

    async def integrations(self) -> List[Dict[str, Any]]:
        return await self.get_integration_status()

    async def publish_alert(self, channel: str, payload: dict) -> bool:
        """Publish alert to realtime channel to notify frontends."""
        await self.broadcast_updates(channel, payload)
        return True
