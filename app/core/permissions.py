from enum import Enum
from typing import Set, List, Any

from app.domain.enums import AdminRoleEnum, OrgUserRoleEnum


class Permission(str, Enum):
    """System-wide permissions."""

    # Admin permissions
    ADMIN_READ = "admin:read"
    ADMIN_WRITE = "admin:write"
    ADMIN_DELETE = "admin:delete"
    ADMIN_USER_MANAGEMENT = "admin:user_management"
    ADMIN_ORGANIZATION_MANAGEMENT = "admin:organization_management"
    ADMIN_SYSTEM_SETTINGS = "admin:system_settings"
    ADMIN_AUDIT_LOGS = "admin:audit_logs"
    ADMIN_ROLE_MANAGEMENT = "admin:role_management"

    # Organization permissions
    ORG_READ = "org:read"
    ORG_WRITE = "org:write"
    ORG_DELETE = "org:delete"
    ORG_MANAGE_SETTINGS = "org:manage_settings"

    # User permissions
    USER_READ = "user:read"
    USER_WRITE = "user:write"
    USER_DELETE = "user:delete"
    ORG_USER_READ = "org_user:read"
    ORG_USER_WRITE = "org_user:write"
    ORG_USER_DELETE = "org_user:delete"
    ORG_USER_INVITE = "org_user:invite"

    # Self-service permissions
    READ_OWN_PROFILE = "self:read_profile"
    UPDATE_OWN_PROFILE = "self:update_profile"
    CHANGE_OWN_PASSWORD = "self:change_password"


# Map roles to permissions
ROLE_PERMISSIONS = {
    # Admin roles
    AdminRoleEnum.SUPERADMIN: {
        Permission.ADMIN_READ,
        Permission.ADMIN_WRITE,
        Permission.ADMIN_DELETE,
        Permission.ADMIN_USER_MANAGEMENT,
        Permission.ADMIN_ORGANIZATION_MANAGEMENT,
        Permission.ADMIN_SYSTEM_SETTINGS,
        Permission.ADMIN_AUDIT_LOGS,
        Permission.ADMIN_ROLE_MANAGEMENT,
        Permission.ORG_READ,
        Permission.ORG_WRITE,
        Permission.ORG_DELETE,
        Permission.ORG_MANAGE_SETTINGS,
        Permission.USER_READ,
        Permission.USER_WRITE,
        Permission.USER_DELETE,
        Permission.ORG_USER_READ,
        Permission.ORG_USER_WRITE,
        Permission.ORG_USER_DELETE,
        Permission.ORG_USER_INVITE,
        Permission.READ_OWN_PROFILE,
        Permission.UPDATE_OWN_PROFILE,
        Permission.CHANGE_OWN_PASSWORD,
    },
    AdminRoleEnum.ADMIN: {
        Permission.ADMIN_READ,
        Permission.ADMIN_ORGANIZATION_MANAGEMENT,
        Permission.ORG_READ,
        Permission.ORG_WRITE,
        Permission.ORG_MANAGE_SETTINGS,
        Permission.USER_READ,
        Permission.USER_WRITE,
        Permission.ORG_USER_READ,
        Permission.ORG_USER_WRITE,
        Permission.ORG_USER_INVITE,
        Permission.READ_OWN_PROFILE,
        Permission.UPDATE_OWN_PROFILE,
        Permission.CHANGE_OWN_PASSWORD,
    },
    # Organization roles
    OrgUserRoleEnum.ADMIN: {
        Permission.ORG_READ,
        Permission.ORG_WRITE,
        Permission.ORG_MANAGE_SETTINGS,
        Permission.USER_READ,
        Permission.USER_WRITE,
        Permission.ORG_USER_READ,
        Permission.ORG_USER_WRITE,
        Permission.ORG_USER_INVITE,
        Permission.READ_OWN_PROFILE,
        Permission.UPDATE_OWN_PROFILE,
        Permission.CHANGE_OWN_PASSWORD,
    },
    OrgUserRoleEnum.USER: {
        Permission.USER_READ,
        Permission.ORG_USER_READ,
        Permission.READ_OWN_PROFILE,
        Permission.UPDATE_OWN_PROFILE,
        Permission.CHANGE_OWN_PASSWORD,
    },
}

_permission_validator = None


def get_user_permissions(user: Any) -> Set[Permission]:
    """Get all permissions for a user based on their role."""
    if not user or not hasattr(user, "role"):
        return set()

    # Handle both string and enum role values
    role = user.role
    if isinstance(role, str):
        # Try to convert string role to enum
        try:
            if hasattr(AdminRoleEnum, role.upper()):
                role = getattr(AdminRoleEnum, role.upper())
            elif hasattr(OrgUserRoleEnum, role.upper()):
                role = getattr(OrgUserRoleEnum, role.upper())
        except (AttributeError, TypeError):
            return set()

    # Grant all permissions to Superadmin
    if role == AdminRoleEnum.SUPERADMIN:
        return set(Permission)

    return ROLE_PERMISSIONS.get(role, set())


def has_permission(user: Any, permission: Permission) -> bool:
    """Check if user has a specific permission."""
    user_permissions = get_user_permissions(user)
    return permission in user_permissions


def has_any_permission(user: Any, permissions: List[Permission]) -> bool:
    user_permissions = get_user_permissions(user)
    return any(p in user_permissions for p in permissions)


def has_all_permissions(user: Any, permissions: List[Permission]) -> bool:
    user_permissions = get_user_permissions(user)
    return all(p in user_permissions for p in permissions)


def get_user_permissions_async(user: Any) -> Set[Permission]:
    """Get user permissions - sync function.
    
    Note: This function is synchronous despite the name. The name is kept
    for backward compatibility. The permission lookup is CPU-bound and
    doesn't require async I/O.
    """
    return get_user_permissions(user)


def set_permission_validator(validator):
    """
    DI setter for PermissionValidator instance.
    This must NOT import PermissionValidator to avoid circular imports.
    """
    global _permission_validator
    _permission_validator = validator
