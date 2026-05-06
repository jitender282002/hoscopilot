"""Role-Based Access Control (RBAC) Middleware (Pure ASGI)."""
from __future__ import annotations

from typing import Optional, Set, List, TYPE_CHECKING, Callable

from fastapi import Request, status, Depends, HTTPException
from fastapi.security import HTTPBearer
from loguru import logger
from starlette.types import ASGIApp, Scope, Receive, Send
from starlette.routing import Match
from fastapi.responses import JSONResponse

if TYPE_CHECKING:
    from app.core.auth.models import CurrentUser
    from app.core.types import AcuronFastAPI


class RBACMiddleware:
    """Pure ASGI Middleware for Role-Based Access Control."""

    def __init__(
        self,
        app: AcuronFastAPI,
        public_paths: Optional[Set[str]] = None,
        public_path_prefixes: Optional[List[str]] = None,
    ):
        self.app = app
        self.public_paths = public_paths or {
            "/",
            "/health",
            "/api/health",
            "/metrics",
            "/docs",
            "/redoc",
            "/openapi.json",
            "/api/v1/dashboard/sse-test",  # Public test page for SSE
        }
        self.public_path_prefixes = public_path_prefixes or [
            "/api/v1/admin-users/auth/",
            "/api/v1/auth/",
            "/api/v1/org-users/auth/",
            "/api/v1/org-users/invite/",
            "/api/v1/admin/auth/",
            "/api/v1/admin/organizations/verify-invite",
            "/api/v1/admin/organizations/set-password",
            "/api/v1/system/",
            "/bot/",
        ]

    def _is_public_path(self, path: str) -> bool:
        if path in self.public_paths:
            return True
        for prefix in self.public_path_prefixes:
            if path.startswith(prefix):
                return True
        return False

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope["path"]
        method = scope.get("method", "")

        # Always allow OPTIONS requests (CORS preflight)
        if method.upper() == "OPTIONS":
            await self.app(scope, receive, send)
            return

        # Skip RBAC for public paths
        if self._is_public_path(path):
            await self.app(scope, receive, send)
            return

        # Get current user from request state (set by AuthContextMiddleware)
        current_user: Optional["CurrentUser"] = scope.get("state", {}).get("current_user")

        # Enforce authentication for non-public paths
        if not current_user:
            logger.warning(
                "Unauthenticated request to protected path blocked",
                extra={
                    "path": path,
                    "method": scope["method"],
                },
            )
            
            response = JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={
                    "status": "error",
                    "message": "Authentication required",
                    "code": "HTTP_401",
                },
                headers={"WWW-Authenticate": "Bearer"},
            )
            await response(scope, receive, send)
            return

        # Log successful authentication
        logger.debug(
            "RBAC check passed",
            extra={
                "user_id": current_user.id,
                "role": current_user.role,
                "path": path,
                "method": scope["method"],
            },
        )

        await self.app(scope, receive, send)


class RoleChecker:
    """Dependency class for checking user roles and authentication."""

    def __init__(self, allowed_roles: Optional[List[str]] = None):
        self.allowed_roles = set(allowed_roles) if allowed_roles else set()
        self.require_role = len(self.allowed_roles) > 0

    async def __call__(
        self, token: str = Depends(HTTPBearer(auto_error=False))
    ) -> "CurrentUser":
        from app.core.middleware.auth_context import current_user_context
        from app.core.middleware.request_context import request_context_var

        current_user = current_user_context.get()
        ctx = request_context_var.get()
        path = ctx.path if ctx else "unknown"
        method = ctx.method if ctx else "unknown"

        if not current_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Not authenticated",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if self.require_role and current_user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required roles: {', '.join(self.allowed_roles)}",
            )

        return current_user


# Convenience dependency instances
from app.domain.enums import AdminRoleEnum
RequireAuthenticated = RoleChecker([])
RequireAdmin = RoleChecker([AdminRoleEnum.ADMIN, AdminRoleEnum.SUPERADMIN])
RequireSuperAdmin = RoleChecker([AdminRoleEnum.SUPERADMIN])
