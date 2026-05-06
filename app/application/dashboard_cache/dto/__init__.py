"""Data Transfer Objects for Dashboard Cache module."""

from .request import (
    GetCacheStatusDTO,
    RefreshCacheDTO,
    InvalidateCacheDTO,
    GetCacheStatsDTO,
)
from .response import (
    CacheStatusResponseDTO,
    CacheRefreshResponseDTO,
    CacheInvalidationResponseDTO,
    CacheStatsResponseDTO,
)

__all__ = [
    "GetCacheStatusDTO",
    "RefreshCacheDTO",
    "InvalidateCacheDTO",
    "GetCacheStatsDTO",
    "CacheStatusResponseDTO",
    "CacheRefreshResponseDTO",
    "CacheInvalidationResponseDTO",
    "CacheStatsResponseDTO",
]
