"""Response DTOs for Dashboard Cache API."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class CacheKeyInfoDTO(BaseModel):
    """DTO for individual cache key information."""

    key: str = Field(..., description="Cache key")
    status: str = Field(..., description="Cache status (active, expired, missing)")
    last_updated: Optional[datetime] = Field(None, description="Last update timestamp")
    expires_at: Optional[datetime] = Field(None, description="Expiration timestamp")
    size_bytes: Optional[int] = Field(None, description="Size in bytes")
    hit_count: Optional[int] = Field(None, description="Number of hits")
    miss_count: Optional[int] = Field(None, description="Number of misses")


class CacheStatusResponseDTO(BaseModel):
    """DTO for cache status response."""

    status: str = Field(..., description="Overall cache status")
    total_keys: int = Field(..., description="Total number of cache keys")
    active_keys: int = Field(..., description="Number of active cache keys")
    expired_keys: int = Field(..., description="Number of expired cache keys")
    cache_info: List[CacheKeyInfoDTO] = Field(
        ..., description="Individual cache key information"
    )
    last_updated: Optional[datetime] = Field(
        None, description="Last overall cache update"
    )


class CacheRefreshResponseDTO(BaseModel):
    """DTO for cache refresh response."""

    message: str = Field(..., description="Success message")
    refreshed_at: datetime = Field(..., description="Refresh timestamp")
    affected_keys: List[str] = Field(..., description="Cache keys that were refreshed")
    total_keys_refreshed: int = Field(..., description="Total number of keys refreshed")
    refresh_duration_ms: Optional[int] = Field(
        None, description="Refresh duration in milliseconds"
    )


class CacheInvalidationResponseDTO(BaseModel):
    """DTO for cache invalidation response."""

    message: str = Field(..., description="Success message")
    invalidated_at: datetime = Field(..., description="Invalidation timestamp")
    invalidated_keys: List[str] = Field(
        ..., description="Cache keys that were invalidated"
    )
    total_keys_invalidated: int = Field(
        ..., description="Total number of keys invalidated"
    )
    dependent_keys_invalidated: List[str] = Field(
        ..., description="Dependent keys that were invalidated"
    )


class CacheStatsDTO(BaseModel):
    """DTO for cache statistics."""

    key: str = Field(..., description="Cache key")
    hit_rate: Optional[float] = Field(None, description="Hit rate percentage")
    hit_count: Optional[int] = Field(None, description="Number of hits")
    miss_count: Optional[int] = Field(None, description="Number of misses")
    size_bytes: Optional[int] = Field(None, description="Size in bytes")
    age_seconds: Optional[int] = Field(None, description="Age in seconds")
    ttl_seconds: Optional[int] = Field(None, description="Time to live in seconds")


class CacheStatsResponseDTO(BaseModel):
    """DTO for cache statistics response."""

    total_cache_size_bytes: Optional[int] = Field(
        None, description="Total cache size in bytes"
    )
    total_keys: int = Field(..., description="Total number of cache keys")
    overall_hit_rate: Optional[float] = Field(
        None, description="Overall hit rate percentage"
    )
    cache_stats: List[CacheStatsDTO] = Field(
        ..., description="Individual cache statistics"
    )
    generated_at: datetime = Field(..., description="Statistics generation timestamp")
