"""Dashboard Cache service."""
from __future__ import annotations

from typing import Any


class DashboardCacheService:
    """Dashboard Cache service providing a unified interface for cache operations."""

    def __init__(
        self,
        create_cache: Any,
        get_cache: Any,
        update_cache: Any,
        delete_cache: Any,
        invalidate_cache: Any,
        list_caches: Any,
        cleanup: Any,
        logger: Any,
    ):
        self.create_cache = create_cache
        self.get_cache = get_cache
        self.update_cache = update_cache
        self.delete_cache = delete_cache
        self.invalidate_cache = invalidate_cache
        self.list_caches = list_caches
        self.cleanup = cleanup
        self.logger = logger
