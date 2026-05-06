"""Context-based authentication dependencies.

These dependencies use the authentication context populated by middleware
instead of re-validating tokens on every request.
"""
from __future__ import annotations

from typing import Optional, TYPE_CHECKING

from fastapi import Request, HTTPException, status
from loguru import logger

if TYPE_CHECKING:
    from app.core.auth.models import CurrentUser


def get_current_user_from_request(request: Request) -> Optional["CurrentUser"]:
    """Get current user from request state.

    This is populated by AuthContextMiddleware.

    Args:
        request: FastAPI request

    Returns:
        CurrentUser if authenticated, None otherwise
    """
    return getattr(request.state, "current_user", None)


def require_authenticated_user(request: Request) -> "CurrentUser":
    """Require an authenticated user.

    This dependency ensures the user is authenticated but doesn't
    check specific roles or permissions.

    Args:
        request: FastAPI request

    Returns:
        CurrentUser

    Raises:
        HTTPException: 401 if not authenticated
    """
    current_user = get_current_user_from_request(request)

    if not current_user:
        logger.warning(
            "Unauthenticated access attempt",
            extra={
                "path": request.url.path,
                "method": request.method,
            }
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return current_user


def get_optional_current_user(request: Request) -> Optional["CurrentUser"]:
    """Get current user if authenticated, None otherwise.

    This is useful for endpoints that work differently for authenticated
    vs unauthenticated users but don't require authentication.

    Args:
        request: FastAPI request

    Returns:
        CurrentUser if authenticated, None otherwise
    """
    return get_current_user_from_request(request)
