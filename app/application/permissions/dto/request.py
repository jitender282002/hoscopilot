"""Request DTOs for Permission API."""

from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any

from pydantic import BaseModel, Field, field_validator, ConfigDict


class PermissionType(str, Enum):
    """Enumeration of permission types."""

    SYSTEM = "system"
    ORGANIZATION = "organization"
    CUSTOM = "custom"
    INTEGRATED = "integrated"


class PermissionScope(str, Enum):
    """Enumeration of permission scopes."""

    GLOBAL = "global"
    ORGANIZATION = "organization"
    DEPARTMENT = "department"
    TEAM = "team"
    USER = "user"


class CreatePermissionDTO(BaseModel):
    """DTO for creating a new permission."""

    name: str = Field(..., description="Permission name", min_length=3, max_length=100)
    display_name: str = Field(
        ..., description="Display name", min_length=3, max_length=100
    )
    description: Optional[str] = Field(
        None, description="Permission description", max_length=500
    )
    resource: str = Field(..., description="Resource type", min_length=2, max_length=50)
    action: str = Field(..., description="Action type", min_length=2, max_length=50)
    permission_type: PermissionType = Field(
        PermissionType.CUSTOM, description="Permission type"
    )
    scope: PermissionScope = Field(
        PermissionScope.ORGANIZATION, description="Permission scope"
    )
    is_system: bool = Field(False, description="Whether this is a system permission")
    parent_permission_id: Optional[str] = Field(
        None, description="Parent permission ID"
    )
    conditions: Dict[str, Any] = Field(
        default_factory=dict, description="Permission conditions"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional permission metadata"
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        if not v.replace("_", "").replace(":", "").isalnum():
            raise ValueError(
                "Name can only contain alphanumeric characters, underscores, and colons"
            )
        return v.lower()

    @field_validator("resource", "action")
    @classmethod
    def validate_resource_action(cls, v):
        if not v.replace("_", "").isalnum():
            raise ValueError(
                "Resource and action can only contain alphanumeric characters and underscores"
            )
        return v.lower()

    model_config = ConfigDict(use_enum_values=True)


class UpdatePermissionDTO(BaseModel):
    """DTO for updating an existing permission."""

    display_name: Optional[str] = Field(
        None, description="Display name", min_length=3, max_length=100
    )
    description: Optional[str] = Field(
        None, description="Permission description", max_length=500
    )
    permission_type: Optional[PermissionType] = Field(
        None, description="Permission type"
    )
    scope: Optional[PermissionScope] = Field(None, description="Permission scope")
    conditions: Optional[Dict[str, Any]] = Field(
        None, description="Permission conditions (will replace existing)"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional permission metadata (will be merged with existing)",
    )

    model_config = ConfigDict(use_enum_values=True)


class GetPermissionDTO(BaseModel):
    """DTO for retrieving a specific permission."""

    permission_id: str = Field(..., description="Permission ID")
    include_children: bool = Field(False, description="Include child permissions")
    include_assignments: bool = Field(
        False, description="Include permission assignments"
    )


class ListPermissionsDTO(BaseModel):
    """DTO for listing permissions with filtering and pagination."""

    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )
    permission_type: Optional[PermissionType] = Field(
        None, description="Filter by permission type"
    )
    scope: Optional[PermissionScope] = Field(
        None, description="Filter by permission scope"
    )
    resource: Optional[str] = Field(None, description="Filter by resource type")
    action: Optional[str] = Field(None, description="Filter by action type")
    is_system: Optional[bool] = Field(None, description="Filter by system permissions")
    search: Optional[str] = Field(None, description="Search by name or display name")

    @field_validator("search")
    @classmethod
    def validate_search(cls, v):
        if v and len(v) < 2:
            raise ValueError("Search query must be at least 2 characters")
        return v

    model_config = ConfigDict(use_enum_values=True)


class DeletePermissionDTO(BaseModel):
    """DTO for deleting a permission."""

    permission_id: str = Field(..., description="Permission ID")
    confirm: bool = Field(..., description="Confirmation flag")
    reason: Optional[str] = Field(
        None, description="Reason for deletion", max_length=500
    )

    @field_validator("confirm")
    @classmethod
    def validate_confirm(cls, v):
        if not v:
            raise ValueError("Permission deletion must be confirmed")
        return v


class ListPermissionResourcesDTO(BaseModel):
    """DTO for listing available permission resources."""

    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )
    search: Optional[str] = Field(None, description="Search by resource name")

    @field_validator("search")
    @classmethod
    def validate_search(cls, v):
        if v and len(v) < 2:
            raise ValueError("Search query must be at least 2 characters")
        return v


class ListPermissionActionsDTO(BaseModel):
    """DTO for listing available permission actions."""

    resource: Optional[str] = Field(None, description="Filter by resource type")
    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )
    search: Optional[str] = Field(None, description="Search by action name")

    @field_validator("search")
    @classmethod
    def validate_search(cls, v):
        if v and len(v) < 2:
            raise ValueError("Search query must be at least 2 characters")
        return v


class CheckPermissionDTO(BaseModel):
    """DTO for checking if a user has a specific permission."""

    user_id: int = Field(..., description="User ID")
    permission_id: str = Field(..., description="Permission ID")
    resource_id: Optional[str] = Field(None, description="Specific resource ID")
    context: Dict[str, Any] = Field(
        default_factory=dict, description="Additional context for permission check"
    )


class GrantPermissionDTO(BaseModel):
    """DTO for granting a permission to a user."""

    user_id: int = Field(..., description="User ID")
    permission_id: str = Field(..., description="Permission ID")
    resource_id: Optional[str] = Field(None, description="Specific resource ID")
    scope: Optional[PermissionScope] = Field(None, description="Permission scope")
    scope_id: Optional[int] = Field(
        None, description="Scope ID (e.g., organization ID)"
    )
    conditions: Dict[str, Any] = Field(
        default_factory=dict, description="Grant conditions"
    )
    expires_at: Optional[datetime] = Field(
        None, description="Permission grant expiration"
    )
    granted_by: int = Field(..., description="ID of the user granting the permission")

    model_config = ConfigDict(use_enum_values=True)


class RevokePermissionDTO(BaseModel):
    """DTO for revoking a permission from a user."""

    user_id: int = Field(..., description="User ID")
    permission_id: str = Field(..., description="Permission ID")
    resource_id: Optional[str] = Field(None, description="Specific resource ID")
    scope: Optional[PermissionScope] = Field(None, description="Permission scope")
    scope_id: Optional[int] = Field(
        None, description="Scope ID (e.g., organization ID)"
    )
    revoked_by: int = Field(..., description="ID of the user revoking the permission")
    reason: Optional[str] = Field(
        None, description="Reason for revocation", max_length=500
    )

    model_config = ConfigDict(use_enum_values=True)
