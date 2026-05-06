"""Request DTOs for Dashboard Cache API."""

from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class GetCacheStatusDTO(BaseModel):
    """DTO for getting cache status."""

    cache_keys: Optional[List[str]] = Field(
        None, description="Specific cache keys to check"
    )
    include_metadata: bool = Field(True, description="Include cache metadata")


class RefreshCacheDTO(BaseModel):
    """DTO for refreshing cache."""

    cache_keys: Optional[List[str]] = Field(
        None, description="Specific cache keys to refresh"
    )
    force_refresh: bool = Field(
        False, description="Force refresh even if cache is fresh"
    )
    include_dependencies: bool = Field(True, description="Refresh dependent cache keys")

    @field_validator("cache_keys")
    @classmethod
    def validate_cache_keys(cls, v):
        if v and len(v) > 100:
            raise ValueError("Too many cache keys (max 100)")
        return v


class InvalidateCacheDTO(BaseModel):
    """DTO for invalidating cache."""

    cache_keys: List[str] = Field(..., description="Cache keys to invalidate")
    invalidate_dependencies: bool = Field(
        True, description="Invalidate dependent cache keys"
    )
    reason: Optional[str] = Field(None, description="Reason for invalidation")

    @field_validator("cache_keys")
    @classmethod
    def validate_cache_keys(cls, v):
        if not v:
            raise ValueError("At least one cache key must be provided")
        if len(v) > 100:
            raise ValueError("Too many cache keys (max 100)")
        return v

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, v):
        if v and len(v) > 500:
            raise ValueError("Reason too long (max 500 characters)")
        return v


class GetCacheStatsDTO(BaseModel):
    """DTO for getting cache statistics."""

    cache_keys: Optional[List[str]] = Field(
        None, description="Specific cache keys to get stats for"
    )
    include_hit_rates: bool = Field(True, description="Include hit rate statistics")
    include_sizes: bool = Field(True, description="Include size statistics")
    include_ages: bool = Field(True, description="Include age statistics")

    @field_validator("cache_keys")
    @classmethod
    def validate_cache_keys(cls, v):
        if v and len(v) > 100:
            raise ValueError("Too many cache keys (max 100)")
        return v
