from __future__ import annotations

import json
import logging
from typing import Optional, AsyncIterator, Any

logger = logging.getLogger(__name__)


class RedisPubSub:
    """Simple Redis pub/sub helper (publish-first). Subscribe helper left as example."""

    def __init__(self, redis_client: Optional[Any]) -> None:
        """
        redis_client: redis.asyncio.Redis instance
        """
        self._redis = redis_client

    async def publish(self, channel: str, payload: dict) -> bool:
        """Publish JSON payload to channel. Returns True if attempted."""
        try:
            data = json.dumps(payload)
            if self._redis:
                await self._redis.publish(channel, data)
            else:
                logger.debug("Redis client not configured — logging pubsub payload: %s %s", channel, data)
            return True
        except Exception as e:
            logger.exception("Failed to publish to channel %s: %s", channel, e)
            return False

    # Example subscribe pattern (consumer code must implement)
    async def subscribe(self, channel: str) -> AsyncIterator[str]:
        """Subscribe generator example — requires redis.asyncio support in runtime."""
        if not self._redis:
            # yield nothing if no redis configured
            return
            yield  # type: ignore
        pubsub = self._redis.pubsub()
        await pubsub.subscribe(channel)
        try:
            async for message in pubsub.listen():
                # message: dict with 'data'
                data = message.get("data")
                if data is None:
                    continue
                # data may be bytes/str
                try:
                    text = data.decode() if isinstance(data, (bytes, bytearray)) else str(data)
                except Exception:
                    text = str(data)
                yield text
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.close()
