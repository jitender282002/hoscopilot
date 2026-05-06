"""Admin Role Enumeration

This module defines the AdminRoleEnum that represents different levels of administrative
privileges within the system. These roles are used to control access to administrative
functions and determine the scope of actions an admin user can perform.

When to use:
- When assigning roles to admin users
- For access control in admin-specific routes and services
- When checking admin permissions
- For admin user management interfaces

Example:
    from app.domain.enums.admin import AdminRoleEnum

    # Check if user is a superadmin
    if user.role == AdminRoleEnum.SUPERADMIN:
        # Allow superadmin actions
        pass

    # Convert string to enum
    role = AdminRoleEnum.from_string("admin")  # Returns AdminRoleEnum.ADMIN
"""
from __future__ import annotations

from typing import List, Set

from .base import BaseEnum


class AdminRoleEnum(BaseEnum):
    """Represents the privilege levels for administrative users in the system.

    These roles determine what administrative actions a user can perform.
    The hierarchy is: SUPERADMIN > ADMIN

    Values:
        ADMIN: Standard administrator with limited privileges.
               Can manage most system settings but cannot manage other admins.
               - Can manage organization settings
               - Can manage users within their scope
               - Cannot modify system-critical settings

        SUPERADMIN: Highest privilege level with full system access.
                    Has all permissions, including admin management.
                    - Can manage all system settings
                    - Can create and manage other admins
                    - Has full access to all features
    """

    ADMIN = "admin"
    SUPERADMIN = "superadmin"

    @classmethod
    def default(cls) -> "AdminRoleEnum":
        """Get the default admin role.

        Returns:
            AdminRoleEnum: The default admin role (ADMIN)
        """
        return cls.ADMIN

    @classmethod
    def from_string(cls, value: str) -> "AdminRoleEnum":
        """Safely convert a string to an AdminRoleEnum.

        Args:
            value: The string value to convert (case-insensitive)

        Returns:
            AdminRoleEnum: The corresponding AdminRoleEnum

        Raises:
            ValueError: If the string doesn't match any AdminRoleEnum

        Example:
            role = AdminRoleEnum.from_string("superadmin")  # Returns AdminRoleEnum.SUPERADMIN
        """
        try:
            return super().from_string(value.lower())
        except ValueError as e:
            raise ValueError(
                f"Invalid AdminRoleEnum: {value}. Must be one of: {', '.join(cls.values())}"
            ) from e

    def is_superadmin(self) -> bool:
        """Check if this role is a superadmin.

        Returns:
            bool: True if the role is SUPERADMIN, False otherwise
        """
        return self is AdminRoleEnum.SUPERADMIN

    def has_admin_privileges(self) -> bool:
        """Check if this role has admin privileges.

        Returns:
            bool: True for any admin role, False otherwise
        """
        return self in {AdminRoleEnum.ADMIN, AdminRoleEnum.SUPERADMIN}

    @classmethod
    def get_all_roles(cls) -> List["AdminRoleEnum"]:
        """Get all available admin roles.

        Returns:
            List[AdminRoleEnum]: List of all admin roles
        """
        return list(cls)

    @classmethod
    def get_role_names(cls) -> List[str]:
        """Get the names of all admin roles.

        Returns:
            List[str]: List of all admin role names
        """
        return [role.name for role in cls]

    @classmethod
    def get_role_values(cls) -> List[str]:
        """Get the string values of all admin roles.

        Returns:
            List[str]: List of all admin role values
        """
        return [role.value for role in cls]

    def get_permissions(self) -> Set[str]:
        """Get the permissions associated with this admin role.

        Returns:
            Set[str]: Set of permission strings
        """
        # This would typically come from a permissions mapping
        permissions = {
            "admin:read",
            "admin:write",
            "user:manage",
        }

        if self == AdminRoleEnum.SUPERADMIN:
            permissions.update(
                {
                    "admin:super",
                    "admin:manage",
                    "system:manage",
                }
            )

        return permissions

    def can_manage_admins(self) -> bool:
        """Check if this role can manage other admins."""
        return self.is_superadmin()

    def can_view_audit_logs(self) -> bool:
        """Check if this role can view audit logs."""
        return self.is_superadmin()
