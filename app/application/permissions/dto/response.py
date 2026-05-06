"""Response DTOs for Permission API."""

from datetime import datetime
from typing import List, Optional, Dict, Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PermissionResponseDTO(BaseModel):
    """Base DTO for permission responses."""

    id: str = Field(..., description="Unique permission ID")
    name: str = Field(..., description="Permission name")
    display_name: str = Field(..., description="Display name")
    description: Optional[str] = Field(None, description="Permission description")
    resource: str = Field(..., description="Resource type")
    action: str = Field(..., description="Action type")
    permission_type: str = Field(..., description="Permission type")
    scope: str = Field(..., description="Permission scope")
    is_system: bool = Field(..., description="Whether this is a system permission")
    parent_permission_id: Optional[str] = Field(
        None, description="Parent permission ID"
    )
    child_permissions: List[str] = Field(
        default_factory=list, description="Child permission IDs"
    )
    conditions: Dict[str, Any] = Field(
        default_factory=dict, description="Permission conditions"
    )
    assignment_count: int = Field(..., description="Number of assignments")
    created_by: Optional[int] = Field(
        None, description="ID of the user who created the permission"
    )
    created_by_name: Optional[str] = Field(
        None, description="Name of the user who created the permission"
    )
    created_at: datetime = Field(..., description="When the permission was created")
    updated_at: datetime = Field(
        ..., description="When the permission was last updated"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional permission metadata"
    )


class PaginationMetadataDTO(BaseModel):
    """Pagination metadata for list responses."""

    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")


class PermissionListResponseDTO(BaseModel, Generic[T]):
    """DTO for paginated list of permissions."""

    items: List[T] = Field(..., description="List of permissions")
    pagination: PaginationMetadataDTO = Field(..., description="Pagination metadata")


class CreatePermissionResponseDTO(BaseModel):
    """Response DTO for creating a permission."""

    id: str = Field(..., description="The ID of the created permission")
    status: str = Field(..., description="Creation status")
    message: str = Field(..., description="Status message")
    created_at: datetime = Field(..., description="When the permission was created")


class UpdatePermissionResponseDTO(BaseModel):
    """Response DTO for updating a permission."""

    id: str = Field(..., description="The ID of the updated permission")
    status: str = Field(..., description="Update status")
    message: str = Field(..., description="Status message")
    updated_at: datetime = Field(..., description="When the permission was updated")


class DeletePermissionResponseDTO(BaseModel):
    """Response DTO for deleting a permission."""

    id: str = Field(..., description="The ID of the deleted permission")
    status: str = Field(..., description="Deletion status")
    message: str = Field(..., description="Status message")
    deleted_at: datetime = Field(..., description="When the permission was deleted")


class PermissionResourceDTO(BaseModel):
    """DTO for permission resource information."""

    name: str = Field(..., description="Resource name")
    display_name: str = Field(..., description="Resource display name")
    description: Optional[str] = Field(None, description="Resource description")
    actions: List[str] = Field(
        default_factory=list, description="Available actions for this resource"
    )
    permission_count: int = Field(
        ..., description="Number of permissions for this resource"
    )


class PermissionResourceListResponseDTO(BaseModel, Generic[T]):
    """DTO for paginated list of permission resources."""

    items: List[T] = Field(..., description="List of resources")
    pagination: PaginationMetadataDTO = Field(..., description="Pagination metadata")


class PermissionActionDTO(BaseModel):
    """DTO for permission action information."""

    name: str = Field(..., description="Action name")
    display_name: str = Field(..., description="Action display name")
    description: Optional[str] = Field(None, description="Action description")
    resources: List[str] = Field(
        default_factory=list, description="Resources this action applies to"
    )
    permission_count: int = Field(
        ..., description="Number of permissions for this action"
    )


class PermissionActionListResponseDTO(BaseModel, Generic[T]):
    """DTO for paginated list of permission actions."""

    items: List[T] = Field(..., description="List of actions")
    pagination: PaginationMetadataDTO = Field(..., description="Pagination metadata")


class PermissionCheckDTO(BaseModel):
    """DTO for permission check result."""

    user_id: int = Field(..., description="User ID")
    permission_id: str = Field(..., description="Permission ID")
    resource_id: Optional[str] = Field(None, description="Resource ID")
    has_permission: bool = Field(..., description="Whether the user has the permission")
    reason: Optional[str] = Field(None, description="Reason for the result")
    checked_at: datetime = Field(..., description="When the permission was checked")


class PermissionGrantResponseDTO(BaseModel):
    """Response DTO for granting a permission."""

    user_id: int = Field(..., description="User ID")
    permission_id: str = Field(..., description="Permission ID")
    resource_id: Optional[str] = Field(None, description="Resource ID")
    scope: str = Field(..., description="Permission scope")
    scope_id: Optional[int] = Field(None, description="Scope ID")
    status: str = Field(..., description="Grant status")
    message: str = Field(..., description="Status message")
    granted_at: datetime = Field(..., description="When the permission was granted")
    granted_by: int = Field(
        ..., description="ID of the user who granted the permission"
    )
    expires_at: Optional[datetime] = Field(
        None, description="Permission grant expiration"
    )


class PermissionRevokeResponseDTO(BaseModel):
    """Response DTO for revoking a permission."""

    user_id: int = Field(..., description="User ID")
    permission_id: str = Field(..., description="Permission ID")
    resource_id: Optional[str] = Field(None, description="Resource ID")
    scope: str = Field(..., description="Permission scope")
    scope_id: Optional[int] = Field(None, description="Scope ID")
    status: str = Field(..., description="Revoke status")
    message: str = Field(..., description="Status message")
    revoked_at: datetime = Field(..., description="When the permission was revoked")
    revoked_by: int = Field(
        ..., description="ID of the user who revoked the permission"
    )


class PermissionStatsResponseDTO(BaseModel):
    """DTO for permission statistics."""

    total_permissions: int = Field(..., description="Total number of permissions")
    permissions_by_type: Dict[str, int] = Field(
        ..., description="Count of permissions by type"
    )
    permissions_by_scope: Dict[str, int] = Field(
        ..., description="Count of permissions by scope"
    )
    permissions_by_resource: Dict[str, int] = Field(
        ..., description="Count of permissions by resource"
    )
    system_permissions: int = Field(..., description="Number of system permissions")
    custom_permissions: int = Field(..., description="Number of custom permissions")
    total_assignments: int = Field(
        ..., description="Total number of permission assignments"
    )
    avg_assignments_per_permission: float = Field(
        ..., description="Average assignments per permission"
    )
    permissions_timeline: Dict[str, int] = Field(
        ..., description="Permission creation timeline"
    )
    last_updated: datetime = Field(
        ..., description="When the statistics were last updated"
    )
