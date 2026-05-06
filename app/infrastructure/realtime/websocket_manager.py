import asyncio
import json
from datetime import datetime, timezone
from typing import Dict, Set, Any

from fastapi import WebSocket


class WebSocketManager:
    """Manages WebSocket connections and broadcasts messages to clients."""

    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {
            "system_health": set(),
            "user_activity": set(),
            "integrations": set()
        }
        self._lock = asyncio.Lock()
    
    def _get_user_notification_channel(self, user_id: int) -> str:
        """Get the notification channel name for a user."""
        return f"user_{user_id}_notifications"

    async def connect(self, websocket: WebSocket, channel: str):
        """Register a WebSocket connection for a specific channel."""
        await websocket.accept()
        async with self._lock:
            self.active_connections.setdefault(channel, set()).add(websocket)
        return channel

    async def disconnect(self, websocket: WebSocket, channel: str):
        """Remove a WebSocket connection from a channel."""
        async with self._lock:
            if channel in self.active_connections:
                self.active_connections[channel].discard(websocket)

    async def broadcast(self, channel: str, message: Any):
        """Broadcast a message to all connections in a channel."""
        if channel not in self.active_connections:
            return

        message_str = json.dumps({
            "type": "update",
            "channel": channel,
            "data": message,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })

        async with self._lock:
            for connection in list(self.active_connections[channel]):
                try:
                    await connection.send_text(message_str)
                except Exception:
                    # Remove dead connections
                    self.active_connections[channel].discard(connection)

    async def subscribe(self, websocket: WebSocket, channel: str):
        """Subscribe a WebSocket to a channel with automatic cleanup."""
        try:
            await self.connect(websocket, channel)
            while True:
                # Keep connection alive, handle ping/pong
                await asyncio.sleep(30)
                await websocket.send_json({"type": "ping"})
        except Exception:
            pass
        finally:
            await self.disconnect(websocket, channel)

# Singleton instance
websocket_manager = WebSocketManager()
