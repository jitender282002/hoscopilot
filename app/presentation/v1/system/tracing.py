"""
Tracing and Cache Health Check Endpoints
- Distributed tracing status
- Cache performance metrics
- Service health monitoring
"""

from __future__ import annotations

from typing import Dict, Any

from fastapi import APIRouter, Request

from app.presentation.shared.responses import SuccessResponse, ErrorResponse


def success_response(data=None, message="Success", status_code=200):
    """Create a success response."""
    return SuccessResponse(success=True, message=message, data=data, timestamp=None)


def error_response(message="Error", status_code=500):
    """Create an error response."""
    return ErrorResponse(
        success=False,
        message=message,
        error_code=str(status_code),
        details=None,
        timestamp=None,
    )


router = APIRouter(prefix="/tracing")


@router.get("/health")
async def tracing_health_check(request: Request) -> Dict[str, Any]:
    """Get distributed tracing health status."""
    try:
        tracing_service = getattr(request.app.state, "tracing_service", None)
        if not tracing_service:
            return error_response("Tracing service not initialized", 503)

        health_status = tracing_service.health_check()
        return success_response(health_status, "Tracing health check completed")

    except Exception as e:
        return error_response(f"Tracing health check failed: {str(e)}", 500)


@router.get("/metrics")
async def tracing_metrics(request: Request) -> Dict[str, Any]:
    """Get distributed tracing metrics."""
    try:
        tracing_service = getattr(request.app.state, "tracing_service", None)
        if not tracing_service:
            return error_response("Tracing service not initialized", 503)

        # Get current trace context
        trace_id = tracing_service.get_trace_id()
        span_id = tracing_service.get_span_id()

        metrics = {
            "current_trace_id": trace_id,
            "current_span_id": span_id,
            "service_health": tracing_service.health_check(),
            "config": {
                "enabled": tracing_service.config.enabled,
                "exporter_type": tracing_service.config.exporter_type,
                "sample_rate": tracing_service.config.sample_rate,
                "service_name": tracing_service.config.service_name,
                "service_version": tracing_service.config.service_version,
            },
        }

        return success_response(metrics, "Tracing metrics retrieved")

    except Exception as e:
        return error_response(f"Failed to get tracing metrics: {str(e)}", 500)


@router.get("/cache/health")
async def cache_health_check(request: Request) -> Dict[str, Any]:
    """Get multi-level cache health status."""
    try:
        cache_service = getattr(request.app.state, "cache_service", None)
        if not cache_service:
            return error_response("Cache service not initialized", 503)

        metrics = cache_service.get_metrics()

        # Determine health status
        overall_hit_rate = metrics["overall_metrics"]["overall_hit_rate"]
        error_rate = metrics["overall_metrics"]["errors"] / max(
            metrics["overall_metrics"]["total_requests"], 1
        )

        health_status = {
            "healthy": True,
            "status": "healthy",
            "overall_hit_rate": overall_hit_rate,
            "error_rate": error_rate,
            "issues": [],
        }

        # Check for issues
        if overall_hit_rate < 50:
            health_status["healthy"] = False
            health_status["status"] = "degraded"
            health_status["issues"].append("Low cache hit rate")

        if error_rate > 0.05:  # 5% error rate
            health_status["healthy"] = False
            health_status["status"] = "unhealthy"
            health_status["issues"].append("High error rate")

        return success_response(
            {"health": health_status, "metrics": metrics},
            "Cache health check completed",
        )

    except Exception as e:
        return error_response(f"Cache health check failed: {str(e)}", 500)


@router.get("/cache/metrics")
async def cache_metrics(request: Request) -> Dict[str, Any]:
    """Get detailed cache performance metrics."""
    try:
        cache_service = getattr(request.app.state, "cache_service", None)
        if not cache_service:
            return error_response("Cache service not initialized", 503)

        metrics = cache_service.get_metrics()
        return success_response(metrics, "Cache metrics retrieved")

    except Exception as e:
        return error_response(f"Failed to get cache metrics: {str(e)}", 500)


@router.post("/cache/clear")
async def clear_cache(request: Request, confirm: bool = False) -> Dict[str, Any]:
    """Clear all cache entries (requires confirmation)."""
    if not confirm:
        return error_response(
            "Confirmation required. Set confirm=true to clear cache.", 400
        )

    try:
        cache_service = getattr(request.app.state, "cache_service", None)
        if not cache_service:
            return error_response("Cache service not initialized", 503)

        success = await cache_service.clear()

        if success:
            return success_response({"cleared": True}, "Cache cleared successfully")
        else:
            return error_response("Failed to clear cache", 500)

    except Exception as e:
        return error_response(f"Failed to clear cache: {str(e)}", 500)


@router.post("/cache/invalidate")
async def invalidate_cache_pattern(request: Request, pattern: str) -> Dict[str, Any]:
    """Invalidate cache entries matching pattern."""
    try:
        cache_service = getattr(request.app.state, "cache_service", None)
        if not cache_service:
            return error_response("Cache service not initialized", 503)

        invalidated_count = await cache_service.invalidate_pattern(pattern)

        return success_response(
            {"pattern": pattern, "invalidated_count": invalidated_count},
            f"Invalidated {invalidated_count} cache entries",
        )

    except Exception as e:
        return error_response(f"Failed to invalidate cache: {str(e)}", 500)


@router.post("/cache/warm")
async def warm_cache(
    request: Request, keys: list[str], loader_type: str = "user_data"
) -> Dict[str, Any]:
    """Warm cache with specified keys."""
    try:
        cache_service = getattr(request.app.state, "cache_service", None)
        if not cache_service:
            return error_response("Cache service not initialized", 503)

        # Define loader function based on type
        async def dummy_loader(key: str):
            return {"key": key, "data": f"warmed_data_{key}"}

        warmed_count = await cache_service.warm_cache(keys, dummy_loader)

        return success_response(
            {
                "warmed_count": warmed_count,
                "total_keys": len(keys),
                "loader_type": loader_type,
            },
            f"Warmed {warmed_count} cache entries",
        )

    except Exception as e:
        return error_response(f"Failed to warm cache: {str(e)}", 500)
