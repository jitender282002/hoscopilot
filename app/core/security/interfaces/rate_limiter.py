"""Rate limiter interface definition."""
from abc import ABC, abstractmethod
from typing import Tuple

class RateLimiterInterface(ABC):
    """Abstract base class for rate limiting implementations."""
    
    @abstractmethod
    async def is_rate_limited(
        self,
        key: str,
        limit: int,
        window: int = 60,
        block_time: int = 300
    ) -> Tuple[bool, int]:
        """Check if the request should be rate limited.
        
        Args:
            key: The rate limit key (e.g., "login:127.0.0.1")
            limit: Maximum number of requests allowed in the time window
            window: Time window in seconds
            block_time: Time in seconds to block after exceeding the limit
            
        Returns:
            Tuple of (is_rate_limited, retry_after_seconds)
        """
        pass
