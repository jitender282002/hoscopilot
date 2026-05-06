"""
Dashboard Cache API Router.

This module provides endpoints for managing the dashboard cache, including status checks,
refreshing cache entries, invalidating cache, and retrieving cache statistics.
"""

from datetime import datetime
from typing import List, Optional, TYPE_CHECKING

from fastapi import APIRouter, Depends, Query, HTTPException, status, Request, Response
from loguru import logger
from pydantic import BaseModel, Field

from app.core.auth import get_current_admin_entity
from app.core.rate_limiter import rate_limit

if TYPE_CHECKING:
    from app.application.dashboard_cache.dto.request import (
        GetCacheStatusDTO,
        RefreshCacheDTO,
        InvalidateCacheDTO,
        GetCacheStatsDTO,
    )
    from app.application.dashboard_cache.dto.response import (
        CacheStatusResponseDTO,
        CacheRefreshResponseDTO,
        CacheInvalidationResponseDTO,
        CacheStatsResponseDTO,
    )
    from app.domain.admin_users.entities import AdminUser

# Import actual types for runtime
from app.application.dashboard_cache.dto.request import (
    GetCacheStatusDTO,
    RefreshCacheDTO,
    InvalidateCacheDTO,
    GetCacheStatsDTO,
)
from app.application.dashboard_cache.dto.response import (
    CacheStatusResponseDTO,
    CacheRefreshResponseDTO,
    CacheInvalidationResponseDTO,
    CacheStatsResponseDTO,
)
from app.presentation.v1.dashboard.dependencies import (
    get_cache_status_use_case,
    refresh_cache_use_case,
    invalidate_cache_use_case,
    get_cache_stats_use_case,
)

# Response models for error cases
class ErrorResponse(BaseModel):
    detail: str
    error_code: Optional[str] = None
    request_id: Optional[str] = None
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


router = APIRouter(
    tags=["Dashboard Cache"],
    responses={
        401: {"model": ErrorResponse, "description": "Unauthorized - Authentication required"},
        403: {"model": ErrorResponse, "description": "Forbidden - Insufficient permissions"},
        404: {"model": ErrorResponse, "description": "Resource not found"},
        422: {"model": ErrorResponse, "description": "Validation error - Invalid input data"},
        429: {"model": ErrorResponse, "description": "Too Many Requests - Rate limit exceeded"},
        500: {"model": ErrorResponse, "description": "Internal Server Error - Something went wrong"},
    },
)


@router.get(
    "/status",
    response_model=CacheStatusResponseDTO,
    responses={
        200: {"description": "Cache status retrieved successfully"},
        500: {"description": "Failed to retrieve cache status"},
    },
    summary="Get Cache Status",
    description="Retrieves the current status of the dashboard cache, including which keys are cached and their metadata.",
    response_description="Cache status information",
)
@rate_limit(limit=100, window=60)  # 100 requests per minute
async def get_cache_status(
    response: Response,
    cache_keys: Optional[List[str]] = Query(
        None,
        description="Specific cache keys to check. If not provided, returns status for all keys.",
        examples=[["dashboard:summary", "dashboard:alerts"]],
    ),
    include_metadata: bool = Query(
        True,
        description="Whether to include detailed metadata about each cache entry.",
    ),
    request: Request = None,
    use_case=Depends(get_cache_status_use_case),
    current_admin: 'AdminUser' = Depends(get_current_admin_entity),
) -> CacheStatusResponseDTO:
    """
    Get current dashboard cache status.

    - **cache_keys**: Specific cache keys to check
    - **include_metadata**: Include cache metadata
    """
    try:
        dto = GetCacheStatusDTO(
            cache_keys=cache_keys,
            include_metadata=include_metadata,
        )

        logger.info(
            "Retrieving dashboard cache status",
            extra={
                "cache_keys": cache_keys,
                "include_metadata": include_metadata,
                "admin_id": current_admin.id,
                "request_id": getattr(request.state, "request_id", None),
            }
        )

        result = await use_case.execute(dto=dto, current_user=current_admin)

        logger.info(
            f"Successfully retrieved cache status with {result.total_keys} keys",
            extra={
                "total_keys": result.total_keys,
                "active_keys": result.active_keys,
                "admin_id": current_admin.id,
            }
        )

        return result

    except Exception as e:
        request_id = getattr(request.state, "request_id", "unknown")
        error_id = f"cache_status_error_{request_id}"

        logger.error(
            f"Error retrieving cache status: {str(e)}",
            extra={
                "admin_id": current_admin.id,
                "request_id": request_id,
                "error_id": error_id,
                "error_type": type(e).__name__,
                "cache_keys": cache_keys,
                "include_metadata": include_metadata,
            },
            exc_info=True
        )

        # Add rate limit headers to the response
        response.headers["X-RateLimit-Limit"] = "100"
        response.headers["X-RateLimit-Remaining"] = "0"
        response.headers["X-RateLimit-Reset"] = str(int(datetime.now().timestamp()) + 60)

        # Return a more detailed error response
        error_detail = {
            "detail": "Failed to retrieve cache status. Please try again later.",
            "error_code": "CACHE_STATUS_ERROR",
            "error_id": error_id,
            "documentation_url": "https://docs.acuron.ai/errors/cache-status-error",
        }

        if isinstance(e, HTTPException):
            raise e

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error_detail
        )


@router.post(
    "/refresh",
    response_model=CacheRefreshResponseDTO,
    status_code=status.HTTP_202_ACCEPTED,
    responses={
        202: {"description": "Cache refresh initiated successfully"},
        400: {"description": "Invalid request parameters"},
        500: {"description": "Failed to refresh cache"},
    },
    summary="Refresh Cache",
    description="Initiates a refresh of the specified cache entries. This operation is asynchronous.",
    response_description="Cache refresh status",
)
@rate_limit(limit=30, window=60)  # 30 requests per minute
async def refresh_dashboard_cache(
    response: Response,
    cache_keys: Optional[List[str]] = Query(
        None,
        description="Specific cache keys to refresh. If not provided, refreshes all keys.",
        examples=[["dashboard:summary", "dashboard:alerts"]],
    ),
    force_refresh: bool = Query(
        False,
        description="If true, forces a refresh even if the cache is not expired.",
    ),
    include_dependencies: bool = Query(
        True,
        description="If true, also refreshes any cache entries that depend on the specified keys.",
    ),
    request: Request = None,
    use_case=Depends(refresh_cache_use_case),
    current_admin: 'AdminUser' = Depends(get_current_admin_entity),
) -> CacheRefreshResponseDTO:
    """
    Refresh dashboard cache data.

    - **cache_keys**: Specific cache keys to refresh
    - **force_refresh**: Force refresh even if cache is fresh
    - **include_dependencies**: Refresh dependent cache keys
    """
    try:
        dto = RefreshCacheDTO(
            cache_keys=cache_keys,
            force_refresh=force_refresh,
            include_dependencies=include_dependencies,
        )

        logger.info(
            "Refreshing dashboard cache",
            extra={
                "cache_keys": cache_keys,
                "force_refresh": force_refresh,
                "include_dependencies": include_dependencies,
                "admin_id": current_admin.id,
                "request_id": getattr(request.state, "request_id", None),
            }
        )

        result = await use_case.execute(dto=dto, current_user=current_admin)

        logger.info(
            f"Successfully refreshed cache with {result.total_keys_refreshed} keys",
            extra={
                "total_keys_refreshed": result.total_keys_refreshed,
                "affected_keys": result.affected_keys,
                "admin_id": current_admin.id,
            }
        )

        return result

    except Exception as e:
        request_id = getattr(request.state, "request_id", "unknown")
        error_id = f"cache_refresh_error_{request_id}"

        logger.error(
            f"Error refreshing cache: {str(e)}",
            extra={
                "admin_id": current_admin.id,
                "request_id": request_id,
                "error_id": error_id,
                "error_type": type(e).__name__,
                "cache_keys": cache_keys,
                "force_refresh": force_refresh,
                "include_dependencies": include_dependencies,
            },
            exc_info=True
        )

        # Add rate limit headers to the response
        response.headers["X-RateLimit-Limit"] = "30"
        response.headers["X-RateLimit-Remaining"] = "0"
        response.headers["X-RateLimit-Reset"] = str(int(datetime.now().timestamp()) + 60)

        # Return a more detailed error response
        error_detail = {
            "detail": "Failed to refresh cache. Please try again later.",
            "error_code": "CACHE_REFRESH_ERROR",
            "error_id": error_id,
            "documentation_url": "https://docs.acuron.ai/errors/cache-refresh-error",
        }

        if isinstance(e, HTTPException):
            raise e

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error_detail
        )


@router.delete(
    "/invalidate",
    response_model=CacheInvalidationResponseDTO,
    status_code=status.HTTP_200_OK,
    responses={
        200: {"description": "Cache invalidation completed successfully"},
        400: {"description": "Invalid request parameters"},
        500: {"description": "Failed to invalidate cache"},
    },
    summary="Invalidate Cache",
    description="Invalidates the specified cache entries, forcing them to be refreshed on next access.",
    response_description="Cache invalidation status",
)
@rate_limit(limit=50, window=60)  # 50 requests per minute
async def invalidate_cache(
    response: Response,
    cache_keys: List[str] = Query(
        ...,
        description="List of cache keys to invalidate. At least one key must be provided.",
        examples=[["dashboard:summary", "dashboard:alerts"]],
        min_items=1,
    ),
    invalidate_dependencies: bool = Query(
        True,
        description="If true, also invalidates any cache entries that depend on the specified keys.",
    ),
    reason: Optional[str] = Query(
        None,
        description="Reason for invalidation (for audit purposes).",
        max_length=500,
    ),
    request: Request = None,
    use_case=Depends(invalidate_cache_use_case),
    current_admin: 'AdminUser' = Depends(get_current_admin_entity),
) -> CacheInvalidationResponseDTO:
    """
    Invalidate dashboard cache entries.

    - **cache_keys**: Cache keys to invalidate
    - **invalidate_dependencies**: Invalidate dependent cache keys
    - **reason**: Reason for invalidation
    """
    try:
        dto = InvalidateCacheDTO(
            cache_keys=cache_keys,
            invalidate_dependencies=invalidate_dependencies,
            reason=reason,
        )

        logger.info(
            f"Invalidating cache for {len(cache_keys)} keys",
            extra={
                "cache_keys": cache_keys,
                "invalidate_dependencies": invalidate_dependencies,
                "reason": reason,
                "admin_id": current_admin.id,
                "request_id": getattr(request.state, "request_id", None),
            }
        )

        result = await use_case.execute(dto=dto, current_user=current_admin)

        logger.info(
            f"Successfully invalidated cache with {result.total_keys_invalidated} keys",
            extra={
                "total_keys_invalidated": result.total_keys_invalidated,
                "invalidated_keys": result.invalidated_keys,
                "admin_id": current_admin.id,
            }
        )

        return result

    except Exception as e:
        request_id = getattr(request.state, "request_id", "unknown")
        error_id = f"cache_invalidation_error_{request_id}"

        logger.error(
            f"Error invalidating cache: {str(e)}",
            extra={
                "admin_id": current_admin.id,
                "request_id": request_id,
                "error_id": error_id,
                "error_type": type(e).__name__,
                "cache_keys": cache_keys,
                "invalidate_dependencies": invalidate_dependencies,
                "reason": reason,
            },
            exc_info=True
        )

        # Add rate limit headers to the response
        response.headers["X-RateLimit-Limit"] = "50"
        response.headers["X-RateLimit-Remaining"] = "0"
        response.headers["X-RateLimit-Reset"] = str(int(datetime.now().timestamp()) + 60)

        # Return a more detailed error response
        error_detail = {
            "detail": "Failed to invalidate cache. Please try again later.",
            "error_code": "CACHE_INVALIDATION_ERROR",
            "error_id": error_id,
            "documentation_url": "https://docs.acuron.ai/errors/cache-invalidation-error",
        }

        if isinstance(e, HTTPException):
            raise e

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error_detail
        )


@router.get(
    "/stats",
    response_model=CacheStatsResponseDTO,
    responses={
        200: {"description": "Cache statistics retrieved successfully"},
        500: {"description": "Failed to retrieve cache statistics"},
    },
    summary="Get Cache Statistics",
    description="Retrieves detailed statistics about the dashboard cache, including hit rates, sizes, and ages.",
    response_description="Cache statistics",
)
@rate_limit(limit=100, window=60)  # 100 requests per minute
async def get_cache_stats(
    response: Response,
    cache_keys: Optional[List[str]] = Query(
        None,
        description="Specific cache keys to get statistics for. If not provided, returns stats for all keys.",
        examples=[["dashboard:summary", "dashboard:alerts"]],
    ),
    include_hit_rates: bool = Query(
        True,
        description="Whether to include hit rate statistics in the response.",
    ),
    include_sizes: bool = Query(
        True,
        description="Whether to include size statistics in the response.",
    ),
    include_ages: bool = Query(
        True,
        description="Whether to include age statistics in the response.",
    ),
    request: Request = None,
    use_case=Depends(get_cache_stats_use_case),
    current_admin: 'AdminUser' = Depends(get_current_admin_entity),
) -> CacheStatsResponseDTO:
    """
    Get dashboard cache statistics.

    - **cache_keys**: Specific cache keys to get stats for
    - **include_hit_rates**: Include hit rate statistics
    - **include_sizes**: Include size statistics
    - **include_ages**: Include age statistics
    """
    try:
        dto = GetCacheStatsDTO(
            cache_keys=cache_keys,
            include_hit_rates=include_hit_rates,
            include_sizes=include_sizes,
            include_ages=include_ages,
        )

        logger.info(
            "Retrieving cache statistics",
            extra={
                "cache_keys": cache_keys,
                "include_hit_rates": include_hit_rates,
                "include_sizes": include_sizes,
                "include_ages": include_ages,
                "admin_id": current_admin.id,
                "request_id": getattr(request.state, "request_id", None),
            }
        )

        result = await use_case.execute(dto=dto, current_user=current_admin)

        logger.info(
            f"Successfully retrieved cache statistics for {result.total_keys} keys",
            extra={
                "total_keys": result.total_keys,
                "total_cache_size_bytes": result.total_cache_size_bytes,
                "overall_hit_rate": result.overall_hit_rate,
                "admin_id": current_admin.id,
            }
        )

        return result

    except Exception as e:
        request_id = getattr(request.state, "request_id", "unknown")
        error_id = f"cache_stats_error_{request_id}"

        logger.error(
            f"Error retrieving cache statistics: {str(e)}",
            extra={
                "admin_id": current_admin.id,
                "request_id": request_id,
                "error_id": error_id,
                "error_type": type(e).__name__,
                "cache_keys": cache_keys,
                "include_hit_rates": include_hit_rates,
                "include_sizes": include_sizes,
                "include_ages": include_ages,
            },
            exc_info=True
        )

        # Add rate limit headers to the response
        response.headers["X-RateLimit-Limit"] = "100"
        response.headers["X-RateLimit-Remaining"] = "0"
        response.headers["X-RateLimit-Reset"] = str(int(datetime.now().timestamp()) + 60)

        # Return a more detailed error response
        error_detail = {
            "detail": "Failed to retrieve cache statistics. Please try again later.",
            "error_code": "CACHE_STATS_ERROR",
            "error_id": error_id,
            "documentation_url": "https://docs.acuron.ai/errors/cache-stats-error",
        }

        if isinstance(e, HTTPException):
            raise e

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error_detail
        )
