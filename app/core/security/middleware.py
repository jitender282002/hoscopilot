"""Security middleware for FastAPI application."""
from fastapi import Request, Response, status, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.types import ASGIApp

from app.core.security.interfaces.rate_limiter import RateLimiterInterface


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Middleware for adding security headers to all responses."""

    def __init__(
        self,
        app: ASGIApp,
        csp: str = "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline';",
        hsts_max_age: int = 31536000,  # 1 year in seconds
    ):
        """Initialize security headers middleware.

        Args:
            app: The ASGI application
            csp: Content Security Policy header value
            hsts_max_age: HSTS max-age in seconds
        """
        super().__init__(app)
        self.csp = csp
        self.hsts_max_age = hsts_max_age
        self.security_headers = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "Content-Security-Policy": self.csp,
            "Strict-Transport-Security": f"max-age={self.hsts_max_age}; includeSubDomains; preload",
            "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
            "Cross-Origin-Opener-Policy": "same-origin",
            "Cross-Origin-Resource-Policy": "same-site",
        }

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        """Add security headers to the response."""
        response = await call_next(request)

        # Add security headers
        for header, value in self.security_headers.items():
            response.headers[header] = value

        return response

class RateLimitExceeded(HTTPException):
    """Exception raised when rate limit is exceeded."""

    def __init__(self, retry_after: int):
        """Initialize rate limit exceeded exception."""
        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error": "rate_limit_exceeded",
                "message": "Too many requests, please try again later.",
                "retry_after": retry_after
            },
            headers={"Retry-After": str(retry_after)}
        )

class RateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware for rate limiting requests."""

    def __init__(
        self,
        app: ASGIApp,
        rate_limiter: RateLimiterInterface,
        limit: int = 100,
        window: int = 60,
        block_time: int = 300,
        paths: list[str] = None
    ):
        """Initialize rate limit middleware.

        Args:
            app: The ASGI application
            rate_limiter: RateLimiter instance
            limit: Maximum number of requests per window
            window: Time window in seconds
            block_time: Time in seconds to block after exceeding the limit
            paths: List of paths to apply rate limiting to (None for all paths)
        """
        super().__init__(app)
        self.rate_limiter = rate_limiter
        self.limit = limit
        self.window = window
        self.block_time = block_time
        self.paths = paths or []

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        """Check rate limit before processing the request."""
        # Skip rate limiting for excluded paths
        if self.paths and request.url.path not in self.paths:
            return await call_next(request)

        # Get client IP
        client_ip = request.client.host if request.client else "unknown"

        # Create rate limit key
        key = f"{request.method}:{request.url.path}:{client_ip}"

        # Check rate limit
        is_limited, retry_after = await self.rate_limiter.is_rate_limited(
            key=key,
            limit=self.limit,
            window=self.window,
            block_time=self.block_time
        )

        if is_limited:
            raise RateLimitExceeded(retry_after=retry_after)

        # Add rate limit headers to response
        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self.limit)

        # Get the current request count using the rate limiter's interface
        is_limited, remaining = await self.rate_limiter.is_rate_limited(
            key=key,
            limit=self.limit,
            window=self.window,
            block_time=self.block_time
        )

        # Calculate remaining requests (limit - current count)
        remaining_requests = max(0, self.limit - (self.limit if is_limited else 0))
        response.headers["X-RateLimit-Remaining"] = str(remaining_requests)

        return response
