"""Organization Enumerations

This module defines enums related to organizations and their members, including:
- OrganizationStatusEnum: Status values for organizations
- OrgUserStatusEnum: Status values for organization users
- OrgUserRoleEnum: Role levels for organization users
- OrgUserPermissionEnum: Fine-grained permissions for organization users

When to use:
- When working with organization-related business logic
- For access control within organization contexts
- When managing organization membership and permissions
- For tracking organization and user status changes

Example:
    from app.domain.enums.organization import (
        OrganizationStatusEnum,
        OrgUserStatusEnum,
        OrgUserRoleEnum,
        OrgUserPermissionEnum
    )

    # Check organization status
    if org.status == OrganizationStatusEnum.ACTIVE:
        # Handle active organization
        pass

    # Check user role and permissions
    if user.role == OrgUserRoleEnum.ADMIN:
        # Grant admin access
        pass
"""
from __future__ import annotations

from typing import List, TypeVar

from .base import BaseEnum

T = TypeVar("T", bound=BaseEnum)


class OrganizationStatusEnum(BaseEnum):
    """Represents the possible status values for an organization.

    Organizations can be in different states that affect their functionality
    and visibility within the system. This follows a workflow lifecycle.

    Workflow States:
        PENDING: Organization registration is pending review.
                 Newly created organizations start in this state.

        APPROVED: Organization has been approved but not yet activated.
                  Waiting for final activation step.

        ACTIVE: Organization is fully operational and accessible.
                All features are available to active organizations.

        INACTIVE: Organization has been deactivated.
                  Inactive organizations have limited functionality and may
                  have restricted access to certain features.

        SUSPENDED: Organization has been temporarily suspended.
                   Usually due to policy violations or payment issues.
                   Can be reactivated after resolution.

        REJECTED: Organization registration was rejected.
                  Terminal state - cannot be activated.

    Status Transitions:
        PENDING -> APPROVED (after review)
        PENDING -> REJECTED (if registration denied)
        APPROVED -> ACTIVE (activation)
        ACTIVE -> INACTIVE (deactivation)
        ACTIVE -> SUSPENDED (suspension)
        INACTIVE -> ACTIVE (reactivation)
        SUSPENDED -> ACTIVE (unsuspension)
    """

    PENDING = "pending"
    APPROVED = "approved"
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    REJECTED = "rejected"

    @classmethod
    def default(cls) -> "OrganizationStatusEnum":
        """Get the default organization status.

        Returns:
            OrganizationStatusEnum: The default status (PENDING) for new organizations
        """
        return cls.PENDING

    @classmethod
    def from_string(cls, value: str) -> "OrganizationStatusEnum":
        """Safely convert a string to an OrganizationStatusEnum.

        Args:
            value: The string value to convert (case-insensitive)

        Returns:
            OrganizationStatusEnum: The corresponding enum value

        Raises:
            ValueError: If the string doesn't match any OrganizationStatusEnum

        Example:
            status = OrganizationStatusEnum.from_string("active")
        """
        try:
            return super().from_string(value.lower())
        except ValueError as e:
            raise ValueError(
                f"Invalid OrganizationStatusEnum: {value}. "
                f"Must be one of: {', '.join(cls.values())}"
            ) from e

    def is_operational(self) -> bool:
        """Check if the organization is in an operational state.

        Returns:
            bool: True if the status is ACTIVE, False otherwise
        """
        return self == OrganizationStatusEnum.ACTIVE

    def is_pending_approval(self) -> bool:
        """Check if the organization is pending approval.

        Returns:
            bool: True if the status is PENDING, False otherwise
        """
        return self == OrganizationStatusEnum.PENDING

    def is_approved(self) -> bool:
        """Check if the organization has been approved.

        Returns:
            bool: True if the status is APPROVED, False otherwise
        """
        return self == OrganizationStatusEnum.APPROVED

    def is_suspended(self) -> bool:
        """Check if the organization is suspended.

        Returns:
            bool: True if the status is SUSPENDED, False otherwise
        """
        return self == OrganizationStatusEnum.SUSPENDED

    def is_rejected(self) -> bool:
        """Check if the organization was rejected.

        Returns:
            bool: True if the status is REJECTED, False otherwise
        """
        return self == OrganizationStatusEnum.REJECTED

    def can_be_activated(self) -> bool:
        """Check if the organization can be activated.

        Returns:
            bool: True if the organization can transition to ACTIVE status
        """
        return self in (
            OrganizationStatusEnum.PENDING,
            OrganizationStatusEnum.APPROVED,
            OrganizationStatusEnum.INACTIVE,
            OrganizationStatusEnum.SUSPENDED,
        )

    def can_be_deactivated(self) -> bool:
        """Check if the organization can be deactivated.

        Returns:
            bool: True if the organization can transition to INACTIVE status
        """
        return self == OrganizationStatusEnum.ACTIVE

    def can_be_approved(self) -> bool:
        """Check if the organization can be approved.

        Returns:
            bool: True if the organization can transition to APPROVED status
        """
        return self == OrganizationStatusEnum.PENDING

    def can_be_suspended(self) -> bool:
        """Check if the organization can be suspended.

        Returns:
            bool: True if the organization can transition to SUSPENDED status
        """
        return self == OrganizationStatusEnum.ACTIVE

    def can_be_rejected(self) -> bool:
        """Check if the organization can be rejected.

        Returns:
            bool: True if the organization can transition to REJECTED status
        """
        return self == OrganizationStatusEnum.PENDING


class OrgUserStatusEnum(BaseEnum):
    """Represents the possible status values for an organization user.

    Tracks the membership state of users within an organization.

    Values:
        INVITED: User has been invited to join the organization but hasn't
                 completed the registration process yet.

        ACTIVE: User is an active member of the organization with full access
                according to their role and permissions.

        INACTIVE: User's access to the organization has been temporarily
                  suspended. They remain in the system but cannot access
                  organization resources.
    """

    INVITED = "invited"
    ACTIVE = "active"
    INACTIVE = "inactive"

    @classmethod
    def default(cls) -> "OrgUserStatusEnum":
        """Get the default user status.

        Returns:
            OrgUserStatusEnum: The default status (INVITED)
        """
        return cls.INVITED

    @classmethod
    def from_string(cls, value: str) -> "OrgUserStatusEnum":
        """Safely convert a string to an OrgUserStatusEnum.

        Args:
            value: The string value to convert (case-insensitive)

        Returns:
            OrgUserStatusEnum: The corresponding enum value

        Raises:
            ValueError: If the string doesn't match any OrgUserStatusEnum

        Example:
            status = OrgUserStatusEnum.from_string("active")
        """
        try:
            return super().from_string(value.lower())
        except ValueError as e:
            raise ValueError(
                f"Invalid OrgUserStatusEnum: {value}. "
                f"Must be one of: {', '.join(cls.values())}"
            ) from e

    def can_access_org(self) -> bool:
        """Check if a user with this status can access the organization.

        Returns:
            bool: True if the user can access the organization, False otherwise
        """
        return self == OrgUserStatusEnum.ACTIVE


class OrgUserRoleEnum(BaseEnum):
    """Represents the role levels for users within an organization.

    Defines the hierarchical access levels for organization members.
    Each role has an associated set of permissions that determine
    what actions the user can perform.

    Values:
        USER: Standard organization member with basic access rights.
              Can view and interact with content but has limited permissions
              to modify organization settings or manage other users.

        ADMIN: Organization administrator with elevated privileges.
               Can manage organization settings, users, and other resources.
               Has full access to all organization features except for
               organization deletion or transfer of ownership.
    """

    USER = "user"
    ADMIN = "admin"

    @classmethod
    def default(cls) -> "OrgUserRoleEnum":
        """Get the default user role.

        Returns:
            OrgUserRoleEnum: The default role (USER)
        """
        return cls.USER

    @classmethod
    def from_string(cls, value: str) -> "OrgUserRoleEnum":
        """Safely convert a string to an OrgUserRoleEnum.

        Args:
            value: The string value to convert (case-insensitive)

        Returns:
            OrgUserRoleEnum: The corresponding enum value

        Raises:
            ValueError: If the string doesn't match any OrgUserRoleEnum

        Example:
            role = OrgUserRoleEnum.from_string("admin")
        """
        try:
            return super().from_string(value.lower())
        except ValueError as e:
            raise ValueError(
                f"Invalid OrgUserRoleEnum: {value}. "
                f"Must be one of: {', '.join(cls.values())}"
            ) from e

    def is_admin(self) -> bool:
        """Check if this role has admin privileges.

        Returns:
            bool: True if the role is ADMIN, False otherwise
        """
        return self == OrgUserRoleEnum.ADMIN

    def get_permission_level(self) -> int:
        """Get the permission level of this role.

        Higher numbers indicate greater permissions.

        Returns:
            int: The permission level (1 for USER, 10 for ADMIN)
        """
        return {
            self.USER: 1,
            self.ADMIN: 10,
        }[self]


class OrgUserPermissionEnum(BaseEnum):
    """Fine-grained permissions that can be assigned to organization users.

    These permissions control access to specific features and functionality
    within an organization. Permissions are designed to be combined to create
    flexible access control rules.

    Permission Structure:
        <resource>:<action>

    Permission Hierarchy:
    - View permissions allow read-only access
    - Generate/Use permissions include view rights
    - Manage permissions include all lower-level permissions for the resource
    """

    # Analytics permissions
    ANALYTICS_VIEW = "analytics:view"  # View analytics data
    ANALYTICS_MANAGE = "analytics:manage"  # Configure and manage analytics

    # LLM permissions
    LLM_USE = "llm:use"  # Use LLM features
    LLM_TRAIN = "llm:train"  # Train and fine-tune models

    # Reports permissions
    REPORTS_VIEW = "reports:view"  # View generated reports
    REPORTS_GENERATE = "reports:generate"  # Generate and export reports

    # User management permissions
    USERS_VIEW = "users:view"  # View user information
    USERS_MANAGE = "users:manage"  # Manage user accounts
    USERS_INVITE = "users:invite"  # Invite new users to the organization

    @classmethod
    def default(cls) -> "OrgUserPermissionEnum":
        """Get the default permission.

        Returns:
            OrgUserPermissionEnum: The default permission (ANALYTICS_VIEW)
        """
        return cls.ANALYTICS_VIEW

    @classmethod
    def from_string(cls, value: str) -> "OrgUserPermissionEnum":
        """Safely convert a string to an OrgUserPermissionEnum.

        Args:
            value: The string value to convert (case-insensitive)

        Returns:
            OrgUserPermissionEnum: The corresponding enum value

        Raises:
            ValueError: If the string doesn't match any OrgUserPermissionEnum

        Example:
            permission = OrgUserPermissionEnum.from_string("analytics:view")
        """
        try:
            return super().from_string(value.lower())
        except ValueError as e:
            raise ValueError(
                f"Invalid OrgUserPermissionEnum: {value}. "
                f"Must be one of: {', '.join(cls.values())}"
            ) from e

    @classmethod
    def get_resource_permissions(cls, resource: str) -> List["OrgUserPermissionEnum"]:
        """Get all permissions for a specific resource.

        Args:
            resource: The resource name (e.g., 'analytics', 'users')

        Returns:
            List[OrgUserPermissionEnum]: List of permissions for the resource

        Example:
            analytics_perms = OrgUserPermissionEnum.get_resource_permissions('analytics')
        """
        return [p for p in cls if p.value.startswith(f"{resource}:")]

    def get_resource(self) -> str:
        """Get the resource part of this permission.

        Returns:
            str: The resource name (e.g., 'analytics', 'users')

        Example:
            resource = OrgUserPermissionEnum.ANALYTICS_VIEW.get_resource()  # 'analytics'
        """
        return self.value.split(":", 1)[0]

    def get_action(self) -> str:
        """Get the action part of this permission.

        Returns:
            str: The action (e.g., 'view', 'manage')

        Example:
            action = OrgUserPermissionEnum.ANALYTICS_VIEW.get_action()  # 'view'
        """
        return self.value.split(":", 1)[1]

    def implies(self, other: "OrgUserPermissionEnum") -> bool:
        """Check if this permission implies another permission.

        A permission implies another if they are for the same resource
        and this permission's action is at least as powerful as the other's.

        Args:
            other: The permission to check against

        Returns:
            bool: True if this permission implies the other, False otherwise

        Example:
            can_manage = OrgUserPermissionEnum.USERS_MANAGE
            can_view = OrgUserPermissionEnum.USERS_VIEW
            can_manage.implies(can_view)  # True
        """
        if self.get_resource() != other.get_resource():
            return False

        # Define permission hierarchy for each resource
        hierarchies = {
            "analytics": ["view", "manage"],
            "llm": ["use", "train"],
            "reports": ["view", "generate"],
            "users": ["view", "invite", "manage"],
        }

        resource = self.get_resource()
        if resource not in hierarchies:
            return False

        hierarchy = hierarchies[resource]
        self_level = (
            hierarchy.index(self.get_action()) if self.get_action() in hierarchy else -1
        )
        other_level = (
            hierarchy.index(other.get_action())
            if other.get_action() in hierarchy
            else -1
        )

        return self_level >= other_level >= 0


class InvitationStatusEnum(BaseEnum):
    """Represents the possible status values for organization invitations.

    Tracks the state of user invitations to organizations.

    Values:
        PENDING: Invitation has been sent but not yet accepted.
                 User can still accept this invitation.

        ACCEPTED: Invitation has been accepted by the user.
                  User account has been created or linked to the organization.

        EXPIRED: Invitation has passed its expiration date.
                 User can no longer accept this invitation.

        REVOKED: Invitation has been manually revoked by an administrator.
                 User cannot accept this invitation.
    """

    PENDING = "pending"
    ACCEPTED = "accepted"
    EXPIRED = "expired"
    REVOKED = "revoked"

    @classmethod
    def default(cls) -> "InvitationStatusEnum":
        """Get the default invitation status.

        Returns:
            InvitationStatusEnum: The default status (PENDING)
        """
        return cls.PENDING

    @classmethod
    def from_string(cls, value: str) -> "InvitationStatusEnum":
        """Safely convert a string to an InvitationStatusEnum.

        Args:
            value: The string value to convert (case-insensitive)

        Returns:
            InvitationStatusEnum: The corresponding enum value

        Raises:
            ValueError: If the string doesn't match any InvitationStatusEnum

        Example:
            status = InvitationStatusEnum.from_string("pending")
        """
        try:
            return super().from_string(value.lower())
        except ValueError as e:
            raise ValueError(
                f"Invalid InvitationStatusEnum: {value}. "
                f"Must be one of: {', '.join(cls.values())}"
            ) from e

    def can_be_accepted(self) -> bool:
        """Check if invitation can be accepted.

        Returns:
            bool: True if the invitation is PENDING, False otherwise
        """
        return self == InvitationStatusEnum.PENDING

    def is_terminal(self) -> bool:
        """Check if this is a terminal state (cannot be changed).

        Returns:
            bool: True if status is ACCEPTED, EXPIRED, or REVOKED
        """
        return self in (
            InvitationStatusEnum.ACCEPTED,
            InvitationStatusEnum.EXPIRED,
            InvitationStatusEnum.REVOKED,
        )

