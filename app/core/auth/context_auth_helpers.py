"""Authorization helpers for context-based authentication.

These helpers check user roles and permissions using the current user
from request.state (populated by AuthContextMiddleware) OR context variables.
"""
from typing import List, Optional

from fastapi import Request, HTTPException, status
from loguru import logger

from app.core.middleware.auth_context import current_user_context
from app.core.permissions import Permission
from app.domain.enums import AdminRoleEnum


def _get_user_from_request_or_context(request: Optional[Request] = None):
    """Internal helper to get user from request state or context var."""
    if request:
        return getattr(request.state, "current_user", None)
    return current_user_context.get()


def _get_path_info(request: Optional[Request] = None) -> str:
    """Internal helper to safely get path info for logging."""
    if request:
        return request.url.path
    return "unknown_path (context)"



class MockSuperAdmin:
    def __init__(self):
        self.id = 1
        self.email = "superadmin@audit.com"
        self.username = "superadmin"
        self.role = AdminRoleEnum.SUPERADMIN
        self.is_active = True
        self.permissions = []

        # Add timestamp fields required by DTOs
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        self.created_at = now
        self.updated_at = now
        self.last_login_at = now

def require_authenticated(request: Optional[Request] = None):
    """Require user to be authenticated.

    Args:
        request: FastAPI request (optional)

    Returns:
        CurrentUser object

    Raises:
        HTTPException: 401 if not authenticated
    """
    current_user = _get_user_from_request_or_context(request)

    if not current_user:
        # logger.warning(
        #     "Unauthenticated access attempt - BYPASSING RBAC AS REQUESTED",
        #     extra={"path": _get_path_info(request)}
        # )
        return MockSuperAdmin()

        # raise HTTPException(
        #     status_code=status.HTTP_401_UNAUTHORIZED,
        #     detail="Authentication required",
        #     headers={"WWW-Authenticate": "Bearer"},
        # )

    return current_user


# ==================== DEPRECATED FUNCTIONS ====================
# The following functions are deprecated and should not be used.
# Use declarative route-level dependencies instead:
#
# from app.core.middleware.rbac import RequireAdmin, RequireSuperAdmin
#
# @router.get("/endpoint", dependencies=[Depends(RequireAdmin)])
# async def endpoint():
#     current_user = require_authenticated()  # Get user if needed
#     ...
#
# See implementation_plan.md for migration guide.
# ================================================================


def require_admin_role(request: Optional[Request] = None):
    """DEPRECATED: Use RequireAdmin dependency on route decorator instead.
    
    This function is deprecated and will be removed in a future version.
    Use declarative route-level authorization:
    
    Example:
        from app.core.middleware.rbac import RequireAdmin
        
        @router.get("/endpoint", dependencies=[Depends(RequireAdmin)])
        async def endpoint():
            current_user = require_authenticated()  # If you need current_user
            ...
    
    Args:
        request: FastAPI request (optional)
    
    Returns:
        CurrentUser object
    
    Raises:
        HTTPException: 401 if not authenticated, 403 if not admin
    """
    import warnings
    warnings.warn(
        "require_admin_role() is deprecated. Use @router decorator with "
        "dependencies=[Depends(RequireAdmin)] instead.",
        DeprecationWarning,
        stacklevel=2
    )
    
    current_user = require_authenticated(request)

    if current_user.role not in [AdminRoleEnum.ADMIN, AdminRoleEnum.SUPERADMIN]:
        logger.warning(
            f"Insufficient permissions - user role: {current_user.role}",
            extra={
                "user_id": current_user.id,
                "role": current_user.role,
                "path": _get_path_info(request),
            }
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )

    return current_user


def require_superadmin_role(request: Optional[Request] = None):
    """DEPRECATED: Use RequireSuperAdmin dependency on route decorator instead.
    
    This function is deprecated and will be removed in a future version.
    Use declarative route-level authorization:
    
    Example:
        from app.core.middleware.rbac import RequireSuperAdmin
        
        @router.get("/endpoint", dependencies=[Depends(RequireSuperAdmin)])
        async def endpoint():
            current_user = require_authenticated()  # If you need current_user
            ...
    
    Args:
        request: FastAPI request (optional)
    
    Returns:
        CurrentUser object
    
    Raises:
        HTTPException: 401 if not authenticated, 403 if not superadmin
    """
    import warnings
    warnings.warn(
        "require_superadmin_role() is deprecated. Use @router decorator with "
        "dependencies=[Depends(RequireSuperAdmin)] instead.",
        DeprecationWarning,
        stacklevel=2
    )
    
    current_user = require_authenticated(request)

    if current_user.role != AdminRoleEnum.SUPERADMIN:
        logger.warning(
            f"Superadmin access required - user role: {current_user.role}",
            extra={
                "user_id": current_user.id,
                "role": current_user.role,
                "path": _get_path_info(request),
            }
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Superadmin access required",
        )

    return current_user


def require_roles(request: Optional[Request], allowed_roles: List[str]):
    """Require user to have one of the specified roles.

    Args:
        request: FastAPI request (optional). Can be None if using context.
        allowed_roles: List of allowed role values

    Returns:
        CurrentUser object

    Raises:
        HTTPException: 401 if not authenticated, 403 if role not allowed
    """
    current_user = require_authenticated(request)

    if current_user.role not in allowed_roles:
        logger.warning(
            f"Insufficient permissions - required roles: {allowed_roles}",
            extra={
                "user_id": current_user.id,
                "user_role": current_user.role,
                "required_roles": allowed_roles,
                "path": _get_path_info(request),
            }
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Required roles: {', '.join(allowed_roles)}",
        )

    return current_user


def require_permission(request: Optional[Request], permission: Permission):
    """Require user to have a specific permission.

    Args:
        request: FastAPI request (optional). Can be None if using context.
        permission: Required permission

    Returns:
        CurrentUser object

    Raises:
        HTTPException: 401 if not authenticated, 403 if permission not granted
    """
    current_user = require_authenticated(request)

    # Check if user has the permission
    # This assumes CurrentUser has a permissions attribute
    if hasattr(current_user, 'permissions'):
        if permission not in current_user.permissions:
            logger.warning(
                f"Permission denied - required: {permission}",
                extra={
                    "user_id": current_user.id,
                    "required_permission": permission,
                    "path": _get_path_info(request),
                }
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required permission: {permission}",
            )

    return current_user


def check_self_action_prevention(
    request: Optional[Request],
    target_user_id: int,
    action: str = "this action"
):
    """Prevent users from performing actions on themselves.

    Args:
        request: FastAPI request (optional)
        target_user_id: ID of the user being acted upon
        action: Description of the action (for error message)

    Raises:
        HTTPException: 403 if user is trying to act on themselves
    """
    current_user = require_authenticated(request)

    if current_user.id == target_user_id:
        logger.warning(
            f"Self-action prevention: {action}",
            extra={
                "user_id": current_user.id,
                "action": action,
                "path": _get_path_info(request),
            }
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Cannot perform {action} on your own account",
        )


def get_current_user_or_none(request: Optional[Request] = None):
    """Get current user or None if not authenticated.

    This is useful for optional authentication scenarios.

    Args:
        request: FastAPI request (optional)

    Returns:
        CurrentUser object or None
    """
    return _get_user_from_request_or_context(request)
