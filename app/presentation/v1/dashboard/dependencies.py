"""Dependencies for Dashboard Cache module."""
import logging

from dependency_injector.wiring import inject, Provide
from fastapi import Depends

from app.bootstrap.application import ApplicationContainer

logger = logging.getLogger(__name__)

@inject
def get_cache_status_use_case(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
):
    """Dependency provider for get cache status use case."""
    return container.dashboard_cache.list_dashboard_caches()

@inject
def refresh_cache_use_case(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
):
    """Dependency provider for refresh cache use case."""
    return container.dashboard_cache.update_dashboard_cache()

@inject
def invalidate_cache_use_case(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
):
    """Dependency provider for invalidate cache use case."""
    return container.dashboard_cache.invalidate_dashboard_cache_by_pattern()

@inject
def get_cache_stats_use_case(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
):
    """Dependency provider for get cache stats use case."""
    return container.dashboard_cache.list_dashboard_caches()
