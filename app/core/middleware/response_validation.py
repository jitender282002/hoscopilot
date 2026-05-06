"""
Response Validation Middleware

Ensures proper response handling and prevents ASGI response completion issues.
"""

from fastapi import Request
from fastapi.responses import JSONResponse
from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.responses.factory import ResponseFactory


class ResponseValidationMiddleware(BaseHTTPMiddleware):
    """Middleware to validate and ensure proper response handling."""

    async def dispatch(self, request: Request, call_next):
        try:
            response = await call_next(request)

            # Ensure response has proper headers
            if hasattr(response, 'headers'):
                # For JSONResponse, ensure content-type is set
                if isinstance(response, JSONResponse) and 'content-type' not in response.headers:
                    response.headers['content-type'] = 'application/json'

            return response

        except Exception as e:
            logger.error(
                f"Error in response validation middleware: {str(e)}",
                exc_info=True,
                extra={
                    "path": request.url.path,
                    "method": request.method,
                }
            )

            # Return a proper error response using ResponseFactory
            return ResponseFactory.error(
                message="Internal server error occurred",
                code="INTERNAL_SERVER_ERROR",
                status_code=500
            )
