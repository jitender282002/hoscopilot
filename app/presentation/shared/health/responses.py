"""Response definitions for health router."""

from __future__ import annotations

# Health check responses
HEALTH_CHECK_RESPONSES = {
    200: {"description": "Service is healthy"},
    503: {"description": "Service is unhealthy"},
}

HEALTH_CHECK_DB_RESPONSES = {
    200: {"description": "Database is accessible"},
    503: {"description": "Database is not accessible"},
}

HEALTH_CHECK_REDIS_RESPONSES = {
    200: {"description": "Redis is accessible"},
    503: {"description": "Redis is not accessible"},
}
