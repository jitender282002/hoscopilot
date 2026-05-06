"""Authentication dependencies for FastAPI endpoints.

This module provides all authentication and authorization dependencies following
SOLID principles and Clean Architecture patterns. It serves as the single source
of truth for auth-related FastAPI dependencies.

Design Principles:
- Single Responsibility: Each dependency has one clear purpose
- Open/Closed: Easily extensible via factory functions
- Dependency Inversion: Dependencies are injected, not hardcoded
- DRY: No duplicated auth logic
"""
from __future__ import annotations

from enum import Enum
from typing import Optional
from typing import Callable, List, Optional, Union

from dependency_injector.wiring import Provide, inject
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.bootstrap.application import ApplicationContainer
from app.core.exceptions import ForbiddenException
from app.core.permissions import Permission
from app.domain.enums import AdminRoleEnum, OrgUserRoleEnum
from .models import CurrentUser

# HTTP Bearer token scheme
# Use auto_error=True for proper Swagger/OpenAPI support
# This ensures Swagger UI shows the "Authorize" button and properly sends tokens
security = HTTPBearer(auto_error=False)  # We handle errors manually to support query param fallback


def get_token_from_header(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> str:
    """Extract Bearer token from Authorization header or query parameter.
    
    Supports both:
    - Authorization header: "Bearer <token>" (preferred, via HTTPBearer security scheme)
    - Query parameter: "?token=<token>" (fallback for SSE/EventSource)
    
    This ensures:
    1. Proper OpenAPI/Swagger documentation (via HTTPBearer security scheme)
    2. Swagger UI "Authorize" button works correctly
    3. EventSource compatibility (query param fallback for SSE)

    Args:
        request: FastAPI Request object (automatically injected)
        credentials: Optional HTTPBearer credentials from security scheme

    Returns:
        Token string

    Raises:
        HTTPException: 401 if no token found
    """
    from loguru import logger
    
    # First, try HTTPBearer credentials (from Authorization header)
    # This is what Swagger UI uses and ensures proper OpenAPI documentation
    if credentials:
        logger.debug(f"Token found via HTTPBearer security scheme for path: {request.url.path}")
        return credentials.credentials
    
    # Fallback to query parameter (for SSE/EventSource compatibility)
    # EventSource API doesn't support custom headers in all browsers
    token = request.query_params.get("token")
    if token:
        logger.debug(f"Token found in query parameter for path: {request.url.path}")
        return token
    
    # No token found in either location
    logger.warning(f"Authentication required - no token found for path: {request.url.path}")
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required",
        headers={"WWW-Authenticate": "Bearer"},
    )


# =============================================================================
# Core Authentication Dependencies
# =============================================================================


@inject
async def get_current_user(
    token: str = Depends(get_token_from_header),
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> CurrentUser:
    """Get the current authenticated user from JWT token.

    This is the foundational authentication dependency. All other auth
    dependencies build upon this one, following the Dependency Inversion Principle.

    Args:
        token: Bearer token string
        container: DI container for accessing JWT service

    Returns:
        CurrentUser instance with decoded token data

    Raises:
        HTTPException: 401 if token is invalid or expired
    """
    from loguru import logger

    try:
        jwt_service = container.security_container.jwt_service()
        payload = await jwt_service.decode_token_async(token)
        return CurrentUser.from_token_payload(payload)
    except Exception as e:
        logger.error(f"Authentication error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user_for_audit(
    user: CurrentUser = Depends(get_current_user),
) -> CurrentUser:
    """Get current user specifically for audit logging purposes.

    This is an alias that makes the intent clear in audit-related code.
    """
    return user


# =============================================================================
# Role-Based Access Control (RBAC) Dependencies
# =============================================================================


def require_role(*roles: Union[AdminRoleEnum, OrgUserRoleEnum, str]) -> Callable:
    """Factory function to create role-based authorization dependencies.

    Following the Factory Pattern, this creates reusable role-checking
    dependencies that can be composed with other dependencies.

    Args:
        *roles: One or more roles that are allowed access

    Returns:
        FastAPI dependency that validates user role

    Example:
        @router.get("/admin-only")
        async def admin_route(user = Depends(require_role(AdminRoleEnum.ADMIN))):
            ...
    """
    # Normalize roles to string values for comparison
    valid_roles = {role.value if isinstance(role, Enum) else role for role in roles}

    async def _require_role(
        user: CurrentUser = Depends(get_current_user),
    ) -> CurrentUser:
        if not hasattr(user, "role") or user.role not in valid_roles:
            role_names = ", ".join(valid_roles)
            raise ForbiddenException(
                detail=f"Required role: {role_names}", code="INSUFFICIENT_ROLE"
            )
        return user

    return _require_role


# Pre-configured Admin role dependencies
require_superadmin = require_role(AdminRoleEnum.SUPERADMIN)
require_admin = require_role(AdminRoleEnum.ADMIN, AdminRoleEnum.SUPERADMIN)
require_admin_only = require_role(AdminRoleEnum.ADMIN)
require_admin_auto = require_admin  # Alias for backward compatibility

# Pre-configured Organization role dependencies
require_org_admin = require_role(OrgUserRoleEnum.ADMIN)
require_org_user = require_role(OrgUserRoleEnum.USER)
require_org_member = require_role(OrgUserRoleEnum.ADMIN, OrgUserRoleEnum.USER)


# =============================================================================
# Permission-Based Access Control Dependencies
# =============================================================================


def require_permission(permission: Permission) -> Callable:
    """Factory to create a dependency requiring a specific permission.

    Args:
        permission: Required permission

    Returns:
        FastAPI dependency that validates user permission
    """

    async def _require_permission(
        user: CurrentUser = Depends(get_current_user),
    ) -> CurrentUser:
        if not user.has_permission(permission):
            raise ForbiddenException(
                detail=f"Missing required permission: {permission.value}",
                code="MISSING_PERMISSION",
            )
        return user

    return _require_permission


def require_any_permission(*permissions: Permission) -> Callable:
    """Factory to create a dependency requiring any of the specified permissions.

    Args:
        *permissions: One or more permissions (user needs at least one)

    Returns:
        FastAPI dependency that validates user has at least one permission
    """

    async def _require_any_permission(
        user: CurrentUser = Depends(get_current_user),
    ) -> CurrentUser:
        if not user.has_any_permission(*permissions):
            perm_names = ", ".join(p.value for p in permissions)
            raise ForbiddenException(
                detail=f"Missing one of required permissions: {perm_names}",
                code="MISSING_PERMISSION",
            )
        return user

    return _require_any_permission


def require_all_permissions(*permissions: Permission) -> Callable:
    """Factory to create a dependency requiring all specified permissions.

    Args:
        *permissions: Permissions that must all be present

    Returns:
        FastAPI dependency that validates user has all permissions
    """

    async def _require_all_permissions(
        user: CurrentUser = Depends(get_current_user),
    ) -> CurrentUser:
        if not user.has_all_permissions(*permissions):
            missing = [p for p in permissions if not user.has_permission(p)]
            perm_names = ", ".join(p.value for p in missing)
            raise ForbiddenException(
                detail=f"Missing required permissions: {perm_names}",
                code="MISSING_PERMISSIONS",
            )
        return user

    return _require_all_permissions


# Pre-configured permission dependencies
require_admin_read = require_permission(Permission.ADMIN_READ)
require_admin_write = require_permission(Permission.ADMIN_WRITE)
require_org_read = require_permission(Permission.ORG_READ)
require_org_write = require_permission(Permission.ORG_WRITE)


# =============================================================================
# Combined Authentication + Authorization Dependencies
# =============================================================================


def require_auth(
    required_permission: Optional[Union[Permission, List[Permission]]] = None,
    required_roles: Optional[List[Union[AdminRoleEnum, OrgUserRoleEnum]]] = None,
) -> Callable:
    """Factory for combined authentication and authorization dependency.

    This provides a flexible way to require both authentication and
    specific authorization (roles and/or permissions) in a single dependency.

    Args:
        required_permission: Single permission or list of permissions (any match)
        required_roles: List of allowed roles (any match)

    Returns:
        FastAPI dependency that validates user authentication and authorization

    Example:
        @router.get("/protected")
        async def protected_route(
            user = Depends(require_auth(
                required_permission=Permission.ADMIN_READ,
                required_roles=[AdminRoleEnum.ADMIN]
            ))
        ):
            ...
    """

    async def _require_auth(
        user: CurrentUser = Depends(get_current_user),
    ) -> CurrentUser:
        # Check roles if specified
        if required_roles:
            role_values = {
                r.value if hasattr(r, "value") else r for r in required_roles
            }
            if user.role not in role_values:
                role_names = ", ".join(role_values)
                raise ForbiddenException(
                    detail=f"Required role: {role_names}", code="INSUFFICIENT_ROLE"
                )

        # Check permissions if specified
        if required_permission:
            permissions = (
                [required_permission]
                if isinstance(required_permission, Permission)
                else required_permission
            )
            if not user.has_any_permission(*permissions):
                perm_names = ", ".join(p.value for p in permissions)
                raise ForbiddenException(
                    detail=f"Missing required permission: {perm_names}",
                    code="MISSING_PERMISSION",
                )

        return user

    return _require_auth


# Pre-configured combined dependencies
require_authenticated = require_auth()
require_superadmin_or_admin = require_auth(
    required_roles=[AdminRoleEnum.SUPERADMIN, AdminRoleEnum.ADMIN]
)
require_org_admin_or_user = require_auth(
    required_roles=[OrgUserRoleEnum.ADMIN, OrgUserRoleEnum.USER]
)


# =============================================================================
# Entity Resolution Dependencies
# =============================================================================


@inject
async def get_current_admin_entity(
    current_user: CurrentUser = Depends(require_admin),
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
):
    """Get the current authenticated admin user as a full AdminUser domain entity.

    This dependency:
    1. Validates the user has admin role (via require_admin)
    2. Fetches the full AdminUser entity from the database
    3. Returns the domain entity (not just JWT CurrentUser)

    Use this when you need the full AdminUser entity with all domain methods.

    Args:
        current_user: Current user from JWT token
        container: DI container for accessing use cases

    Returns:
        AdminUser domain entity

    Raises:
        HTTPException: 404 if admin user not found in database
    """
    from loguru import logger

    try:
        # Get the admin user repository use case from container
        get_admin_use_case = container.admin_users_container.get_admin_user_by_id()
        admin_user = await get_admin_use_case.execute(int(current_user.id))
        return admin_user
    except Exception as e:
        logger.error(
            f"Failed to fetch admin entity for user {current_user.id}: {str(e)}"
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Admin user not found"
        )


@inject
async def get_current_superadmin_entity(
    current_user: CurrentUser = Depends(require_superadmin),
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
):
    """Get the current authenticated superadmin user as a full AdminUser domain entity.

    This dependency:
    1. Validates the user has SUPERADMIN role (via require_superadmin)
    2. Fetches the full AdminUser entity from the database
    3. Returns the domain entity (not just JWT CurrentUser)

    Use this when you need the full AdminUser entity for superadmin-only operations.

    Args:
        current_user: Current user from JWT token
        container: DI container for accessing use cases

    Returns:
        AdminUser domain entity

    Raises:
        HTTPException: 404 if admin user not found in database
    """
    from loguru import logger

    try:
        # Get the admin user repository use case from container
        get_admin_use_case = container.admin_users_container.get_admin_user_by_id()
        admin_user = await get_admin_use_case.execute(int(current_user.id))
        return admin_user
    except Exception as e:
        logger.error(
            f"Failed to fetch superadmin entity for user {current_user.id}: {str(e)}"
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Admin user not found"
        )


# =============================================================================
# Special Authorization Dependencies
# =============================================================================


async def RequireAdminOrganizationManagement(
    request: Request,
    user: CurrentUser = Depends(get_current_user),
) -> CurrentUser:
    """Dependency for organization management with cross-org admin access.

    This handles the special case where:
    - Platform admins (SUPERADMIN, ADMIN) can manage any organization
    - Org admins can only manage their own organization

    Args:
        request: FastAPI request object (to extract org_id from path)
        user: Current authenticated user

    Returns:
        CurrentUser if authorized

    Raises:
        ForbiddenException: If user doesn't have access
    """
    org_id = request.path_params.get("organization_id")

    # Platform admins can access any organization
    if user.has_role(AdminRoleEnum.SUPERADMIN, AdminRoleEnum.ADMIN):
        return user

    # Org admins can only access their own organization
    if user.has_role(OrgUserRoleEnum.ADMIN):
        if org_id is None:
            raise ForbiddenException(
                detail="Organization ID required", code="ORG_ID_REQUIRED"
            )

        user_org = user.organization_id or user.tenant_id
        if user_org is not None and str(user_org) == str(org_id):
            return user

    raise ForbiddenException(detail="Access denied", code="INSUFFICIENT_PERMISSIONS")


# =============================================================================
# Exports
# =============================================================================

__all__ = [
    # Core
    "CurrentUser",
    "get_current_user",
    "get_current_user_for_audit",
    "security",
    # Role-based
    "require_role",
    "require_superadmin",
    "require_admin",
    "require_admin_only",
    "require_admin_auto",
    "require_org_admin",
    "require_org_user",
    "require_org_member",
    # Permission-based
    "require_permission",
    "require_any_permission",
    "require_all_permissions",
    "require_admin_read",
    "require_admin_write",
    "require_org_read",
    "require_org_write",
    # Combined
    "require_auth",
    "require_authenticated",
    "require_superadmin_or_admin",
    "require_org_admin_or_user",
    # Entity Resolution
    "get_current_admin_entity",
    "get_current_superadmin_entity",
    # Special
    "RequireAdminOrganizationManagement",
]
