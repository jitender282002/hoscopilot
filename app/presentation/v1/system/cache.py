"""
Cache Monitoring API – Comprehensive cache performance and health monitoring
- Real-time cache metrics and statistics
- Cache health checks and diagnostics
- Cache invalidation controls and management
- Performance analytics and reporting
"""

from datetime import datetime, timezone
from typing import Optional, Dict, Any, List

from dependency_injector.wiring import inject, Provide
from fastapi import APIRouter, Depends, Query

from app.bootstrap.application import ApplicationContainer
from app.infrastructure.cache.cache_invalidation_service import CacheInvalidationService
from app.infrastructure.cache.dashboard_cache_service import DashboardCacheService
from app.infrastructure.cache.query_cache_service import QueryCacheService
from app.infrastructure.cache.redis_cache_service import RedisCacheService
from app.presentation.shared.responses import SuccessResponse, ErrorResponse

router = APIRouter(prefix="/cache")


@inject
def get_cache_service(
    service: RedisCacheService = Depends(Provide[ApplicationContainer.cache_service]),
) -> RedisCacheService:
    """Get cache service from DI container."""
    return service


@inject
def get_dashboard_cache_service(
    service: DashboardCacheService = Depends(
        Provide[ApplicationContainer.dashboard_cache_service]
    ),
) -> DashboardCacheService:
    """Get dashboard cache service from DI container."""
    return service


@inject
def get_query_cache_service(
    service: QueryCacheService = Depends(
        Provide[ApplicationContainer.query_cache_service]
    ),
) -> QueryCacheService:
    """Get query cache service from DI container."""
    return service


@inject
def get_cache_invalidation_service(
    service: CacheInvalidationService = Depends(
        Provide[ApplicationContainer.cache_invalidation_service]
    ),
) -> CacheInvalidationService:
    """Get cache invalidation service from DI container."""
    return service


@router.get("/health", summary="Cache Health Check")
async def cache_health_check(
    cache_service: RedisCacheService = Depends(get_cache_service),
) -> SuccessResponse[Dict[str, Any]]:
    """
    Perform comprehensive cache health check.

    Returns:
        Health status of all cache services with detailed diagnostics
    """
    try:
        health_result = cache_service.health_check()

        # Get additional health metrics
        dashboard_health = "unknown"  # Would need to be implemented
        query_health = "unknown"  # Would need to be implemented

        overall_health = "healthy"
        if not health_result.get("healthy", False):
            overall_health = "unhealthy"

        health_data = {
            "overall_status": overall_health,
            "redis_cache": health_result,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "services": {
                "redis_cache": health_result.get("healthy", False),
                "dashboard_cache": dashboard_health,
                "query_cache": query_health,
            },
        }

        return SuccessResponse(data=health_data, message="Cache health check completed")

    except Exception as e:
        return ErrorResponse(
            message="Cache health check failed", details={"error": str(e)}
        )


@router.get("/metrics", summary="Cache Performance Metrics")
async def get_cache_metrics(
    cache_service: RedisCacheService = Depends(get_cache_service),
    dashboard_cache: DashboardCacheService = Depends(get_dashboard_cache_service),
    query_cache: QueryCacheService = Depends(get_query_cache_service),
    invalidation_service: CacheInvalidationService = Depends(
        get_cache_invalidation_service
    ),
) -> SuccessResponse[Dict[str, Any]]:
    """
    Get comprehensive cache performance metrics.

    Returns:
        Detailed metrics for all cache services including hit rates, error counts, etc.
    """
    try:
        # Get metrics from all cache services
        redis_metrics = cache_service.get_metrics()
        dashboard_metrics = dashboard_cache.get_metrics()
        query_metrics = query_cache.get_metrics()
        invalidation_metrics = invalidation_service.get_metrics()

        # Calculate overall metrics
        total_hits = redis_metrics.get("hits", 0) + query_metrics.get("hits", 0)
        total_misses = redis_metrics.get("misses", 0) + query_metrics.get("misses", 0)
        total_requests = total_hits + total_misses
        overall_hit_rate = (
            (total_hits / total_requests * 100) if total_requests > 0 else 0
        )

        metrics_data = {
            "overall": {
                "total_requests": total_requests,
                "total_hits": total_hits,
                "total_misses": total_misses,
                "overall_hit_rate_percent": round(overall_hit_rate, 2),
                "total_errors": redis_metrics.get("errors", 0)
                + query_metrics.get("errors", 0)
                + invalidation_metrics.get("errors", 0),
            },
            "redis_cache": redis_metrics,
            "dashboard_cache": dashboard_metrics,
            "query_cache": query_metrics,
            "invalidation_service": invalidation_metrics,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        return SuccessResponse(
            data=metrics_data, message="Cache metrics retrieved successfully"
        )

    except Exception as e:
        return ErrorResponse(
            message="Failed to retrieve cache metrics", details={"error": str(e)}
        )


@router.get("/statistics", summary="Cache Statistics")
async def get_cache_statistics(
    query_cache: QueryCacheService = Depends(get_query_cache_service),
) -> SuccessResponse[Dict[str, Any]]:
    """
    Get comprehensive cache statistics and analytics.

    Returns:
        Detailed statistics including cache efficiency, rule performance, etc.
    """
    try:
        statistics = query_cache.get_cache_statistics()

        return SuccessResponse(
            data=statistics, message="Cache statistics retrieved successfully"
        )

    except Exception as e:
        return ErrorResponse(
            message="Failed to retrieve cache statistics", details={"error": str(e)}
        )


@router.get("/dashboard/{organization_id}", summary="Organization Dashboard Cache")
async def get_organization_dashboard_cache(
    organization_id: int,
    dashboard_cache: DashboardCacheService = Depends(get_dashboard_cache_service),
) -> SuccessResponse[Dict[str, Any]]:
    """
    Get dashboard cache summary for an organization.

    Args:
        organization_id: Organization ID

    Returns:
        Dashboard cache summary with widget information
    """
    try:
        summary = dashboard_cache.get_organization_cache_summary(organization_id)

        return SuccessResponse(
            data=summary,
            message=f"Dashboard cache summary for organization {organization_id}",
        )

    except Exception as e:
        return ErrorResponse(
            message=f"Failed to get dashboard cache for organization {organization_id}",
            details={"error": str(e)},
        )


@router.post(
    "/invalidate/organization/{organization_id}",
    summary="Invalidate Organization Cache",
)
async def invalidate_organization_cache(
    organization_id: int,
    invalidation_service: CacheInvalidationService = Depends(
        get_cache_invalidation_service
    ),
) -> SuccessResponse[Dict[str, Any]]:
    """
    Invalidate all cache for a specific organization.

    Args:
        organization_id: Organization ID

    Returns:
        Invalidation results with counts by cache type
    """
    try:
        results = invalidation_service.invalidate_organization_cache(organization_id)

        return SuccessResponse(
            data={
                "organization_id": organization_id,
                "invalidation_results": results,
                "total_invalidated": sum(results.values()),
            },
            message=f"Cache invalidation completed for organization {organization_id}",
        )

    except Exception as e:
        return ErrorResponse(
            message=f"Failed to invalidate cache for organization {organization_id}",
            details={"error": str(e)},
        )


@router.post("/invalidate/table/{table_name}", summary="Invalidate Table Cache")
async def invalidate_table_cache(
    table_name: str,
    organization_id: Optional[int] = Query(
        None, description="Organization ID for scoped invalidation"
    ),
    invalidation_service: CacheInvalidationService = Depends(
        get_cache_invalidation_service
    ),
) -> SuccessResponse[Dict[str, Any]]:
    """
    Invalidate cache dependent on a specific database table.

    Args:
        table_name: Database table name
        organization_id: Optional organization ID for scoped invalidation

    Returns:
        Invalidation results
    """
    try:
        invalidated_count = invalidation_service.invalidate_table_cache(
            table_name, organization_id
        )

        return SuccessResponse(
            data={
                "table_name": table_name,
                "organization_id": organization_id,
                "invalidated_count": invalidated_count,
            },
            message=f"Cache invalidation completed for table {table_name}",
        )

    except Exception as e:
        return ErrorResponse(
            message=f"Failed to invalidate cache for table {table_name}",
            details={"error": str(e)},
        )


@router.post("/invalidate/pattern", summary="Invalidate Cache Pattern")
async def invalidate_cache_pattern(
    pattern: str,
    organization_id: Optional[int] = Query(
        None, description="Organization ID for scoped invalidation"
    ),
    invalidation_service: CacheInvalidationService = Depends(
        get_cache_invalidation_service
    ),
) -> SuccessResponse[Dict[str, Any]]:
    """
    Invalidate cache keys matching a pattern.

    Args:
        pattern: Redis key pattern (e.g., "dashboard:widgets:*")
        organization_id: Optional organization ID for scoped invalidation

    Returns:
        Invalidation results
    """
    try:
        invalidated_count = invalidation_service.invalidate_pattern(
            pattern, organization_id
        )

        return SuccessResponse(
            data={
                "pattern": pattern,
                "organization_id": organization_id,
                "invalidated_count": invalidated_count,
            },
            message=f"Pattern invalidation completed for {pattern}",
        )

    except Exception as e:
        return ErrorResponse(
            message=f"Failed to invalidate pattern {pattern}", details={"error": str(e)}
        )


@router.get("/invalidation/rules", summary="Cache Invalidation Rules")
async def get_invalidation_rules(
    invalidation_service: CacheInvalidationService = Depends(
        get_cache_invalidation_service
    ),
) -> SuccessResponse[List[Dict[str, Any]]]:
    """
    Get all cache invalidation rules.

    Returns:
        List of cache invalidation rules with their configurations
    """
    try:
        rules = invalidation_service.list_rules()

        rules_data = [
            {
                "name": rule.name,
                "pattern": rule.pattern,
                "strategy": rule.strategy.value,
                "trigger": rule.trigger.value,
                "delay_seconds": rule.delay_seconds,
                "priority": rule.priority,
                "enabled": rule.enabled,
                "dependencies": rule.dependencies or [],
            }
            for rule in rules
        ]

        return SuccessResponse(
            data=rules_data, message="Invalidation rules retrieved successfully"
        )

    except Exception as e:
        return ErrorResponse(
            message="Failed to retrieve invalidation rules", details={"error": str(e)}
        )


@router.get("/invalidation/events", summary="Recent Cache Invalidation Events")
async def get_invalidation_events(
    limit: int = Query(50, ge=1, le=200, description="Number of events to return"),
    invalidation_service: CacheInvalidationService = Depends(
        get_cache_invalidation_service
    ),
) -> SuccessResponse[List[Dict[str, Any]]]:
    """
    Get recent cache invalidation events.

    Args:
        limit: Maximum number of events to return

    Returns:
        List of recent invalidation events with details
    """
    try:
        events = invalidation_service.get_recent_events(limit)

        return SuccessResponse(
            data=events, message=f"Retrieved {len(events)} recent invalidation events"
        )

    except Exception as e:
        return ErrorResponse(
            message="Failed to retrieve invalidation events", details={"error": str(e)}
        )


@router.post("/metrics/reset", summary="Reset Cache Metrics")
async def reset_cache_metrics(
    cache_service: RedisCacheService = Depends(get_cache_service),
    dashboard_cache: DashboardCacheService = Depends(get_dashboard_cache_service),
    query_cache: QueryCacheService = Depends(get_query_cache_service),
    invalidation_service: CacheInvalidationService = Depends(
        get_cache_invalidation_service
    ),
) -> SuccessResponse[Dict[str, Any]]:
    """
    Reset all cache metrics and counters.

    Returns:
        Confirmation of metrics reset
    """
    try:
        # Reset metrics for all services
        cache_service.reset_metrics()
        dashboard_cache.reset_metrics()
        query_cache.reset_metrics()
        invalidation_service.reset_metrics()

        return SuccessResponse(
            data={"reset_at": datetime.now(timezone.utc).isoformat()},
            message="All cache metrics have been reset",
        )

    except Exception as e:
        return ErrorResponse(
            message="Failed to reset cache metrics", details={"error": str(e)}
        )


@router.get("/info", summary="Cache Service Information")
async def get_cache_info(
    cache_service: RedisCacheService = Depends(get_cache_service),
) -> SuccessResponse[Dict[str, Any]]:
    """
    Get information about cache services and configuration.

    Returns:
        Cache service information and configuration details
    """
    try:
        info = cache_service.get_info()

        # Add additional service information
        service_info = {
            "cache_services": {
                "redis_cache": "active",
                "dashboard_cache": "active",
                "query_cache": "active",
                "invalidation_service": "active",
            },
            "redis_info": info,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        return SuccessResponse(
            data=service_info,
            message="Cache service information retrieved successfully",
        )

    except Exception as e:
        return ErrorResponse(
            message="Failed to retrieve cache information", details={"error": str(e)}
        )
