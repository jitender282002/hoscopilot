from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional, Dict, Any

from pydantic import Field

from app.domain.dashboard_cache.value_objects import CacheType, CacheStatus
from app.domain.shared.entities.base_entity import BaseEntity


class DashboardCache(BaseEntity):
    """Domain entity for dashboard cache entries."""

    key: str = Field(..., description="Cache key")
    cache_type: CacheType = Field(..., description="Type of cache")
    data: Dict[str, Any] = Field(default_factory=dict, description="Cached data")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Metadata")
    ttl: int = Field(3600, description="Time to live in seconds")
    expires_at: datetime = Field(..., description="Expiration timestamp")
    user_id: Optional[str] = Field(
        None, description="User ID associated with this cache"
    )
    status: CacheStatus = Field(CacheStatus.ACTIVE, description="Cache status")

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat() if v else None}

    def is_stale(self) -> bool:
        """Check if the cache entry is stale/expired."""
        return datetime.now(timezone.utc).replace(tzinfo=None) > self.expires_at
