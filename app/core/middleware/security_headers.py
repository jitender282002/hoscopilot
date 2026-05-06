import logging
import time
import uuid
from typing import Optional

from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address
from starlette.types import ASGIApp, Scope, Receive, Send

from app.core.config import Settings
from app.infrastructure.redis.redis_client import RedisClient

logger = logging.getLogger(__name__)

limiter = Limiter(key_func=get_remote_address)


class SecurityHeadersMiddleware:
    """Pure ASGI Middleware for security headers and rate limiting."""

    def __init__(
        self,
        app: ASGIApp,
        settings: Settings,
        redis_client: Optional[RedisClient] = None,
        rate_limit: Optional[int] = None,
        rate_window: Optional[int] = None,
    ) -> None:
        self.app = app
        self.settings = settings
        self.redis_client = redis_client

        # Rate limiting configuration
        self.rate_limit_enabled = settings.RATE_LIMIT_ENABLED
        self.rate_limit_header = settings.RATE_LIMIT_HEADER
        self.rate_limit = rate_limit or (int(settings.RATE_LIMIT.split("/")[0]) if settings.RATE_LIMIT else 100)
        self.rate_window = rate_window or settings.RATE_LIMIT_WINDOW

        # Security headers configuration
        from app.core.middleware.security_config import SecurityConfig
        hsts_config = None
        if settings.SECURE_HSTS_SECONDS > 0 and settings.ENV != "development":
            hsts_config = SecurityConfig.get_hsts_header(
                hsts_seconds=settings.SECURE_HSTS_SECONDS,
                include_subdomains=settings.SECURE_HSTS_INCLUDE_SUBDOMAINS,
                preload=settings.SECURE_HSTS_PRELOAD,
            )
        self.security_headers = SecurityConfig.get_headers(env=settings.ENV, hsts_config=hsts_config)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive)
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        scope["state"]["request_id"] = request_id

        start_time = time.time()

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                process_time = time.time() - start_time
                
                # Add security headers
                for header, value in self.security_headers.items():
                    message["headers"].append((header.lower().encode(), value.encode()))
                
                # Add request ID and timing headers
                message["headers"].append((b"x-request-id", request_id.encode()))
                message["headers"].append((b"x-process-time", str(process_time).encode()))

            await send(message)

        await self.app(scope, receive, send_wrapper)
