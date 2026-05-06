"""Core middleware for handling cross-cutting concerns like request IDs and security."""

import time
import uuid

from fastapi import Request, Response, FastAPI
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.core.config import Settings
from app.core.middleware.security_headers import SecurityHeadersMiddleware


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Middleware that adds a unique request ID to each request and response."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # Generate or get request ID
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())

        # Store request ID in request state
        request.state.request_id = request_id

        # Process the request
        start_time = time.time()
        response = await call_next(request)

        # Add request ID to response headers
        response.headers["X-Request-ID"] = request_id

        # Add request timing
        process_time = time.time() - start_time
        response.headers["X-Process-Time"] = str(process_time)

        return response


def setup_middleware(app: FastAPI, settings: Settings) -> None:
    """Set up all middleware for the application.

    Args:
        app: FastAPI application
        settings: Application settings (injected)
    """
    app.add_middleware(RequestIDMiddleware)

    # Use factory pattern to inject settings into SecurityHeadersMiddleware
    app.add_middleware(SecurityHeadersMiddleware, settings=settings)

    # Add other middleware as needed
    if settings.ENV != "test":
        from fastapi.middleware.trustedhost import TrustedHostMiddleware
        from fastapi.middleware.gzip import GZipMiddleware

        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=settings.ALLOWED_HOSTS,
        )
        app.add_middleware(GZipMiddleware)


# Re-export limiter if security_headers defines it (bootstrap expects `limiter` from this module)
try:
    from app.core.middleware.security_headers import limiter  # type: ignore
except Exception:
    limiter = None
