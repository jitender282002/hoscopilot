"""User Type Enumeration

This module defines the UserType enum that categorizes users into high-level types
used throughout the application for access control and permission management.

When to use:
- When you need to determine the general category of a user (admin vs org user)
- For high-level access control decisions in middleware or route guards
- When initializing user sessions or tokens
- For analytics and reporting on user base composition

Example:
    from app.domain.enums.user_type import UserType

    # Check user type
    if user.user_type == UserType.ADMIN:
        # Handle admin user
    elif user.user_type == UserType.ORG_USER:
        # Handle organization user

Note:
    This is different from role enums (AdminRoleEnum, OrgUserRoleEnum) which define
    permissions within a user type. UserType is a top-level discriminator.
"""
from __future__ import annotations

from .base import BaseEnum


class UserType(BaseEnum):
    """Represents the high-level classification of users in the system.

    This enum is used to distinguish between different categories of users
    for the purpose of access control and routing decisions.

    Values:
        ADMIN: System administrators with global access to the platform.
               These users can manage system-wide settings and have elevated privileges.

        ORG_USER: Organization-specific users with access limited to their organization.
                  Their permissions are defined by their organization role.
    """

    ADMIN = "admin"
    ORG_USER = "org_user"

    @classmethod
    def default(cls) -> 'UserType':
        """Get the default user type.

        Returns:
            UserType: The default user type (ORG_USER)
        """
        return cls.ORG_USER

    @classmethod
    def from_string(cls, value: str) -> 'UserType':
        """Safely convert a string to a UserType.

        Args:
            value: The string value to convert (case-insensitive)

        Returns:
            UserType: The corresponding UserType enum

        Raises:
            ValueError: If the string doesn't match any UserType

        Example:
            user_type = UserType.from_string("admin")  # Returns UserType.ADMIN
        """
        try:
            return super().from_string(value.lower())
        except ValueError as e:
            raise ValueError(
                f"Invalid UserType: {value}. Must be one of: {', '.join(cls.values())}"
            ) from e

    def is_admin(self) -> bool:
        """Check if this user type is an admin.

        Returns:
            bool: True if the user is an admin, False otherwise
        """
        return self == UserType.ADMIN

    def is_org_user(self) -> bool:
        """Check if this user type is an organization user.

        Returns:
            bool: True if the user is an org user, False otherwise
        """
        return self == UserType.ORG_USER
