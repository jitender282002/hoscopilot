"""Permission Enumerations

This module defines enums related to access control and permissions, including:
- DeletePermissionEnum: Defines who can delete resources
- CreatePermissionEnum: Defines who can create resources

When to use:
- When defining access control rules for resources
- For implementing fine-grained permission checks
- When configuring resource-level permissions
- For implementing role-based access control (RBAC)

Example:
    from app.domain.enums.permissions import (
        DeletePermissionEnum,
        CreatePermissionEnum
    )

    # Check delete permissions
    can_delete = DeletePermissionEnum.ORG_ADMIN_ONLY.can_delete(
        is_org_admin=True,
        is_owner=False
    )

    # Check create permissions
    can_create = CreatePermissionEnum.ORG_MEMBERS.can_create(
        is_org_member=True
    )
"""
from __future__ import annotations

from typing import TypeVar

from .base import BaseEnum

T = TypeVar('T', bound=BaseEnum)


class DeletePermissionEnum(BaseEnum):
    """Defines who has permission to delete resources in the system.

    This enum implements a hierarchical permission model where each level includes
    the permissions of the levels above it. The hierarchy from most to least
    restrictive is:

    1. NO_ONE (most restrictive)
    2. ORG_USER_ONLY
    3. ORG_ADMIN_ONLY
    4. ORG_ADMIN_OR_SUPERADMIN
    5. ADMIN_ONLY
    6. SUPERADMIN_ONLY
    7. EVERYONE (least restrictive)

    Values:
        NO_ONE: No one can delete the resource, not even superadmins.
                This is the most restrictive setting and should be used for
                system-critical resources that should never be deleted.

        ORG_USER_ONLY: Only the user who created the resource can delete it.
                      This is useful for user-generated content where the creator
                      should have full control.

        ORG_ADMIN_ONLY: Only organization administrators can delete the resource.
                       This is useful for organization-level resources that should
                       only be managed by admins.

        ORG_ADMIN_OR_SUPERADMIN: Both organization admins and system superadmins
                                can delete the resource. This is useful for resources
                                that need to be managed at both levels.

        ADMIN_ONLY: Only system administrators can delete the resource.
                   This is for system-level resources that should not be deletable
                   by regular users or organization admins.

        SUPERADMIN_ONLY: Only superadmins can delete the resource.
                        This is the most restrictive setting that still allows
                        deletion by someone with elevated privileges.

        EVERYONE: Anyone, including unauthenticated users, can delete the resource.
                 This is the least restrictive setting and should be used with
                 extreme caution.
    """

    NO_ONE = "no_one"
    ORG_USER_ONLY = "org_user_only"
    ORG_ADMIN_ONLY = "org_admin_only"
    ORG_ADMIN_OR_SUPERADMIN = "org_admin_or_superadmin"
    ADMIN_ONLY = "admin_only"
    SUPERADMIN_ONLY = "superadmin_only"
    EVERYONE = "everyone"

    @classmethod
    def default(cls) -> "DeletePermissionEnum":
        """Get the default delete permission level.

        Returns:
            DeletePermissionEnum: The default permission level (NO_ONE)

        Note:
            The default is set to NO_ONE as a security best practice to ensure
            that resources are only deletable when explicitly configured.
        """
        return cls.NO_ONE

    @classmethod
    def from_string(cls, value: str) -> "DeletePermissionEnum":
        """Safely convert a string to a DeletePermissionEnum.

        Args:
            value: The string value to convert (case-insensitive)

        Returns:
            DeletePermissionEnum: The corresponding enum value

        Raises:
            ValueError: If the string doesn't match any DeletePermissionEnum

        Example:
            permission = DeletePermissionEnum.from_string("org_admin_only")
        """
        try:
            return super().from_string(value.lower())
        except ValueError as e:
            raise ValueError(
                f"Invalid DeletePermissionEnum: {value}. "
                f"Must be one of: {', '.join(cls.values())}"
            ) from e

    def can_delete(
        self,
        is_superadmin: bool = False,
        is_admin: bool = False,
        is_org_admin: bool = False,
        is_owner: bool = False,
    ) -> bool:
        """Check if the current permission level allows deletion.

        This method evaluates whether a user with the given roles has permission
        to delete a resource based on the current permission level.

        Args:
            is_superadmin: Whether the user has superadmin privileges.
                          Superadmins typically have full system access.

            is_admin: Whether the user has admin privileges.
                     Admins have elevated permissions but not as extensive as superadmins.

            is_org_admin: Whether the user is an organization administrator.
                         Organization admins have elevated permissions within their organization.

            is_owner: Whether the user is the owner/creator of the resource.
                     Ownership typically grants additional permissions.

        Returns:
            bool: True if the user has permission to delete, False otherwise.
                  The evaluation follows the permission hierarchy where more permissive
                  roles inherit the permissions of more restrictive ones.

        Example:
            # Check if an org admin can delete
            can_delete = DeletePermissionEnum.ORG_ADMIN_ONLY.can_delete(
                is_org_admin=True
            )

            # Check if the owner can delete
            can_delete = DeletePermissionEnum.ORG_USER_ONLY.can_delete(
                is_owner=True
            )
        """
        # Everyone can delete if permission is set to EVERYONE
        if self == self.EVERYONE:
            return True

        # No one can delete if permission is set to NO_ONE
        if self == self.NO_ONE:
            return False

        # Superadmins can delete if permission allows any admin or higher
        if is_superadmin and self in {
            self.SUPERADMIN_ONLY,
            self.ADMIN_ONLY,
            self.ORG_ADMIN_OR_SUPERADMIN,
            self.ORG_ADMIN_ONLY,
            self.ORG_USER_ONLY,
        }:
            return True

        # Admins can delete if permission allows admins or lower
        if is_admin and self in {
            self.ADMIN_ONLY,
            self.ORG_ADMIN_OR_SUPERADMIN,
            self.ORG_ADMIN_ONLY,
            self.ORG_USER_ONLY,
        }:
            return True

        # Org admins can delete if permission allows org admins or lower
        if is_org_admin and self in {
            self.ORG_ADMIN_OR_SUPERADMIN,
            self.ORG_ADMIN_ONLY,
            self.ORG_USER_ONLY,
        }:
            return True

        # Owners can delete if permission is set to ORG_USER_ONLY
        if is_owner and self == self.ORG_USER_ONLY:
            return True

        return False

    def is_more_restrictive_than(self, other: "DeletePermissionEnum") -> bool:
        """Check if this permission is more restrictive than another.

        Args:
            other: The other permission to compare against

        Returns:
            bool: True if this permission is more restrictive

        Example:
            is_more_restrictive = (
                DeletePermissionEnum.NO_ONE
                .is_more_restrictive_than(DeletePermissionEnum.EVERYONE)
            )  # True
        """
        order = [
            self.NO_ONE,
            self.SUPERADMIN_ONLY,
            self.ADMIN_ONLY,
            self.ORG_ADMIN_OR_SUPERADMIN,
            self.ORG_ADMIN_ONLY,
            self.ORG_USER_ONLY,
            self.EVERYONE,
        ]
        return order.index(self) < order.index(other)


class CreatePermissionEnum(BaseEnum):
    """Defines who has permission to create resources in the system.

    This enum implements a hierarchical permission model where each level includes
    the permissions of the levels above it. The hierarchy from most to least
    restrictive is:

    1. NO_ONE (most restrictive)
    2. SUPERADMIN_ONLY
    3. ADMIN_ONLY
    4. ORG_ADMINS
    5. ORG_MEMBERS
    6. AUTHENTICATED_USERS
    7. EVERYONE (least restrictive)

    Values:
        NO_ONE: No one can create the resource, not even superadmins.
                This is the most restrictive setting.

        SUPERADMIN_ONLY: Only superadmins can create the resource.

        ADMIN_ONLY: Only system administrators can create the resource.

        ORG_ADMINS: Organization administrators can create the resource.

        ORG_MEMBERS: Any member of the organization can create the resource.

        AUTHENTICATED_USERS: Any authenticated user can create the resource.

        EVERYONE: Anyone, including unauthenticated users, can create the resource.
                 This is the least restrictive setting.
    """

    NO_ONE = "no_one"
    SUPERADMIN_ONLY = "superadmin_only"
    ADMIN_ONLY = "admin_only"
    ORG_ADMINS = "org_admins"
    ORG_MEMBERS = "org_members"
    AUTHENTICATED_USERS = "authenticated_users"
    EVERYONE = "everyone"

    @classmethod
    def default(cls) -> "CreatePermissionEnum":
        """Get the default create permission level.

        Returns:
            CreatePermissionEnum: The default permission level (AUTHENTICATED_USERS)

        Note:
            The default is set to AUTHENTICATED_USERS as a reasonable default
            that requires authentication but allows most users to create resources.
        """
        return cls.AUTHENTICATED_USERS

    @classmethod
    def from_string(cls, value: str) -> "CreatePermissionEnum":
        """Safely convert a string to a CreatePermissionEnum.

        Args:
            value: The string value to convert (case-insensitive)

        Returns:
            CreatePermissionEnum: The corresponding enum value

        Raises:
            ValueError: If the string doesn't match any CreatePermissionEnum

        Example:
            permission = CreatePermissionEnum.from_string("org_members")
        """
        try:
            return super().from_string(value.lower())
        except ValueError as e:
            raise ValueError(
                f"Invalid CreatePermissionEnum: {value}. "
                f"Must be one of: {', '.join(cls.values())}"
            ) from e

    def can_create(
        self,
        is_authenticated: bool = False,
        is_superadmin: bool = False,
        is_admin: bool = False,
        is_org_admin: bool = False,
        is_org_member: bool = False,
    ) -> bool:
        """Check if the current permission level allows creation.

        This method evaluates whether a user with the given roles has permission
        to create a resource based on the current permission level.

        Args:
            is_authenticated: Whether the user is authenticated.
                            Unauthenticated users can only create if permission is EVERYONE.

            is_superadmin: Whether the user has superadmin privileges.
                          Superadmins typically have full system access.

            is_admin: Whether the user has admin privileges.
                     Admins have elevated permissions but not as extensive as superadmins.

            is_org_admin: Whether the user is an organization administrator.
                         Organization admins have elevated permissions within their organization.

            is_org_member: Whether the user is a member of the organization.
                          Organization members have basic permissions within their organization.

        Returns:
            bool: True if the user has permission to create, False otherwise.
                  The evaluation follows the permission hierarchy where more permissive
                  roles inherit the permissions of more restrictive ones.

        Example:
            # Check if an org member can create
            can_create = CreatePermissionEnum.ORG_MEMBERS.can_create(
                is_authenticated=True,
                is_org_member=True
            )
        """
        # Everyone can create if permission is set to EVERYONE
        if self == self.EVERYONE:
            return True

        # No one can create if permission is set to NO_ONE
        if self == self.NO_ONE:
            return False

        # Check for superadmin access
        if is_superadmin:
            return True

        # Check for admin access
        if is_admin and self in {
            self.ADMIN_ONLY,
            self.ORG_ADMINS,
            self.ORG_MEMBERS,
            self.AUTHENTICATED_USERS,
        }:
            return True

        # Check for org admin access
        if is_org_admin and self in {
            self.ORG_ADMINS,
            self.ORG_MEMBERS,
            self.AUTHENTICATED_USERS,
        }:
            return True

        # Check for org member access
        if is_org_member and self in {
            self.ORG_MEMBERS,
            self.AUTHENTICATED_USERS,
        }:
            return True

        # Check for authenticated user access
        if is_authenticated and self == self.AUTHENTICATED_USERS:
            return True

        return False

    def is_more_restrictive_than(self, other: "CreatePermissionEnum") -> bool:
        """Check if this permission is more restrictive than another.

        Args:
            other: The other permission to compare against

        Returns:
            bool: True if this permission is more restrictive

        Example:
            is_more_restrictive = (
                CreatePermissionEnum.NO_ONE
                .is_more_restrictive_than(CreatePermissionEnum.EVERYONE)
            )  # True
        """
        order = [
            self.NO_ONE,
            self.SUPERADMIN_ONLY,
            self.ADMIN_ONLY,
            self.ORG_ADMINS,
            self.ORG_MEMBERS,
            self.AUTHENTICATED_USERS,
            self.EVERYONE,
        ]
        return order.index(self) < order.index(other)
