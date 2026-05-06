"""Server-Sent Events (SSE) Manager for one-way real-time notifications."""

import asyncio
import json
from datetime import datetime, timezone
from typing import Dict, Set, Any, Optional
from uuid import uuid4


class SSEManager:
    """Manages Server-Sent Events connections for real-time notifications."""

    def __init__(self):
        # Map of channel -> set of message queues (one per connection)
        self.active_connections: Dict[str, Set[asyncio.Queue]] = {}
        self._lock = asyncio.Lock()

    def _get_user_notification_channel(self, user_id: int) -> str:
        """Get the notification channel name for a user."""
        return f"user_{user_id}_notifications"

    async def create_connection(self, channel: str) -> asyncio.Queue:
        """Create a new SSE connection queue for a channel."""
        queue = asyncio.Queue()
        async with self._lock:
            self.active_connections.setdefault(channel, set()).add(queue)
        return queue

    async def remove_connection(self, channel: str, queue: asyncio.Queue):
        """Remove an SSE connection queue from a channel."""
        async with self._lock:
            if channel in self.active_connections:
                self.active_connections[channel].discard(queue)
                # Clean up empty channels
                if not self.active_connections[channel]:
                    del self.active_connections[channel]

    async def broadcast(self, channel: str, message: Any):
        """Broadcast a message to all SSE connections in a channel."""
        async with self._lock:
            if channel not in self.active_connections or not self.active_connections[channel]:
                return

            # Format message as SSE event
            message_data = {
                "type": "notification",
                "channel": channel,
                "data": message,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
            # Send message to all queues in this channel
            queues_to_remove = []
            for queue in list(self.active_connections[channel]):
                try:
                    queue.put_nowait(message_data)
                except asyncio.QueueFull:
                    # Queue is full, remove it
                    queues_to_remove.append(queue)
                except Exception:
                    # Connection might be dead, remove it
                    queues_to_remove.append(queue)
            
            # Clean up dead connections
            for queue in queues_to_remove:
                self.active_connections[channel].discard(queue)

    async def stream_events(self, channel: str):
        """Stream SSE events for a connection."""
        queue = await self.create_connection(channel)
        
        try:
            # Send initial connection message immediately (flush immediately)
            connection_msg = f"data: {json.dumps({'type': 'connected', 'channel': channel, 'timestamp': datetime.now(timezone.utc).isoformat()})}\n\n"
            yield connection_msg
            # Give event loop a chance to send the message
            await asyncio.sleep(0.1)
            
            # Send keepalive every 5 seconds (reduced for faster response in Swagger)
            keepalive_interval = 5.0
            last_keepalive = asyncio.get_event_loop().time()
            
            while True:
                try:
                    # Wait for message with shorter timeout for more frequent keepalives
                    message = await asyncio.wait_for(queue.get(), timeout=keepalive_interval)
                    yield f"data: {json.dumps(message)}\n\n"
                    last_keepalive = asyncio.get_event_loop().time()
                except asyncio.TimeoutError:
                    # Send keepalive comment to keep connection alive
                    current_time = asyncio.get_event_loop().time()
                    if current_time - last_keepalive >= keepalive_interval:
                        yield f": keepalive {datetime.now(timezone.utc).isoformat()}\n\n"
                        last_keepalive = current_time
                        
        except asyncio.CancelledError:
            pass
        except Exception as e:
            # Log error but don't break the stream
            import logging
            logging.getLogger(__name__).error(f"Error in SSE stream for {channel}: {e}")
        finally:
            await self.remove_connection(channel, queue)

    async def send_event(self, channel: str, event_type: str, data: Any):
        """Send a specific SSE event to a channel."""
        event_data = {
            "type": event_type,
            "channel": channel,
            "data": data,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        await self.broadcast(channel, event_data)


# Singleton instance
sse_manager = SSEManager()
