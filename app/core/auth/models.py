"""Authentication models for the application.

This module defines the core authentication models used throughout the application.
Following DDD principles, these are value objects representing authenticated user state.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional, Set

from app.core.permissions import Permission, get_user_permissions
from app.domain.enums import AdminRoleEnum, OrgUserRoleEnum


@dataclass
class CurrentUser:
    """Represents the currently authenticated user from JWT token.

    This is a lightweight value object that holds the essential user information
    extracted from a valid JWT token. It follows the Single Responsibility Principle
    by only handling user identity concerns.

    Attributes:
        sub: Subject identifier (user ID) from JWT
        role: User's role as string value
        user_type: Type of user ('admin' or 'org_user')
        tenant_id: Organization/tenant ID for multi-tenant context
        email: User's email address (optional)
        organization_id: Organization ID for org users (optional)
    """

    sub: str
    role: str
    user_type: Optional[str] = None
    tenant_id: Optional[str] = None
    email: Optional[str] = None
    organization_id: Optional[str] = None
    name: Optional[str] = None
    is_active: bool = True
    _extra: dict = field(default_factory=dict, repr=False)

    def __post_init__(self):
        """Handle any additional fields passed during initialization."""
        # Convert role to Enum if it's a string, to support method access
        if isinstance(self.role, str) and self.user_type == "admin":
            try:
                self.role = AdminRoleEnum(self.role)
            except ValueError:
                pass  # Keep as string if invalid
        elif isinstance(self.role, str) and self.user_type == "org_user":
            try:
                self.role = OrgUserRoleEnum(self.role)
            except ValueError:
                pass

    @classmethod
    def from_token_payload(cls, payload: Any) -> "CurrentUser":
        """Create CurrentUser from JWT token payload.

        Args:
            payload: Token payload (Pydantic model or dict)

        Returns:
            CurrentUser instance
        """
        if hasattr(payload, "model_dump"):
            data = payload.model_dump()
        elif isinstance(payload, dict):
            data = payload
        else:
            data = vars(payload) if hasattr(payload, "__dict__") else {}

        # Extract known fields
        known_fields = {
            "sub",
            "role",
            "user_type",
            "tenant_id",
            "email",
            "organization_id",
            "name",
            "is_active",
        }
        known_data = {k: v for k, v in data.items() if k in known_fields}
        extra_data = {k: v for k, v in data.items() if k not in known_fields}

        instance = cls(**known_data)
        instance._extra = extra_data

        # Set extra attributes dynamically
        for key, value in extra_data.items():
            setattr(instance, key, value)

        return instance

    @property
    def id(self) -> str:
        """Alias for sub (user ID)."""
        return self.sub

    @property
    def permissions(self) -> Set[Permission]:
        """Get user's permissions based on role."""
        return get_user_permissions(self)

    def has_role(self, *roles: AdminRoleEnum | OrgUserRoleEnum | str) -> bool:
        """Check if user has any of the specified roles.

        Args:
            *roles: Role enums or string values to check

        Returns:
            True if user has any of the specified roles
        """
        role_values = {r.value if hasattr(r, "value") else r for r in roles}
        return self.role in role_values

    def has_permission(self, permission: Permission) -> bool:
        """Check if user has a specific permission.

        Args:
            permission: Permission to check

        Returns:
            True if user has the permission
        """
        return permission in self.permissions

    def has_any_permission(self, *permissions: Permission) -> bool:
        """Check if user has any of the specified permissions.

        Args:
            *permissions: Permissions to check

        Returns:
            True if user has any of the specified permissions
        """
        user_perms = self.permissions
        return any(p in user_perms for p in permissions)

    def has_all_permissions(self, *permissions: Permission) -> bool:
        """Check if user has all of the specified permissions.

        Args:
            *permissions: Permissions to check

        Returns:
            True if user has all of the specified permissions
        """
        user_perms = self.permissions
        return all(p in user_perms for p in permissions)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary representation.

        Returns:
            Dictionary with user information
        """
        result = {
            "id": self.sub,
            "sub": self.sub,
            "role": self.role,
            "user_type": self.user_type,
            "tenant_id": self.tenant_id,
            "permissions": [p.value for p in self.permissions],
        }

        # Add optional fields if present
        for attr in ["email", "name", "organization_id"]:
            value = getattr(self, attr, None)
            if value is not None:
                result[attr] = value

        return result
