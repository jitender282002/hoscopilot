"""Authentication Context Middleware (Pure ASGI)."""
from __future__ import annotations

from contextvars import ContextVar
from typing import Optional, TYPE_CHECKING

from fastapi import Request
from loguru import logger
from starlette.types import ASGIApp, Scope, Receive, Send

if TYPE_CHECKING:
    from app.core.auth.models import CurrentUser

# Context variable for current user - accessible throughout the application
current_user_context: ContextVar[Optional["CurrentUser"]] = ContextVar(
    "current_user", default=None
)

class AuthContextMiddleware:
    """Pure ASGI Middleware to extract and validate authentication tokens.
    
    Avoids BaseHTTPMiddleware to prevent response buffering.
    """

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive)
        current_user: Optional["CurrentUser"] = None
        
        # Try to extract and validate token from header first, then query parameter
        token = None
        auth_header = request.headers.get("Authorization")
        
        if auth_header:
            parts = auth_header.split()
            if len(parts) == 2 and parts[0].lower() == "bearer":
                token = parts[1]
        
        # Fallback to query parameter (for SSE/EventSource compatibility)
        if not token:
            token = request.query_params.get("token")
        
        if token:
            try:
                # Get JWT service from app container
                container = scope["app"].state.container
                jwt_service = container.security_container.jwt_service()
                
                # Decode token
                payload = await jwt_service.decode_token_async(token)
                
                # Import here to avoid circular imports
                from app.core.auth.models import CurrentUser
                
                # Create CurrentUser from token payload
                current_user = CurrentUser.from_token_payload(payload)
                
                logger.debug(
                    f"Authenticated user from token",
                    extra={
                        "user_id": current_user.id,
                        "role": current_user.role,
                        "path": request.url.path,
                        "token_source": "header" if auth_header else "query_param",
                    }
                )
                
            except Exception as e:
                logger.debug(
                    f"Token validation failed: {str(e)}",
                    extra={
                        "path": request.url.path,
                        "error": str(e),
                    }
                )
        
        # Store in scope/request state
        scope["state"]["current_user"] = current_user
        
        # Store in context variable
        token = current_user_context.set(current_user)
        
        try:
            await self.app(scope, receive, send)
        finally:
            # Clear context after request
            current_user_context.reset(token)

def get_current_user_from_context() -> Optional["CurrentUser"]:
    """Get the current user from context variable."""
    return current_user_context.get()
