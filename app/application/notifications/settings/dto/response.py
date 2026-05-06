"""Response DTOs for Notification Settings API."""

from datetime import datetime
from typing import List, Optional, Dict, Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class NotificationSettingsResponseDTO(BaseModel):
    """Base DTO for notification settings responses."""

    id: int = Field(..., description="Unique settings ID")
    settings_type: str = Field(..., description="Type of notification settings")
    scope: str = Field(..., description="Settings scope")
    organization_id: Optional[int] = Field(None, description="Organization ID")
    organization_name: Optional[str] = Field(None, description="Organization name")
    user_id: Optional[int] = Field(None, description="User ID")
    user_name: Optional[str] = Field(None, description="User name")
    is_enabled: bool = Field(
        ..., description="Whether notifications of this type are enabled"
    )
    configuration: Dict[str, Any] = Field(
        default_factory=dict, description="Configuration settings"
    )
    rate_limits: Dict[str, Any] = Field(
        default_factory=dict, description="Rate limiting configuration"
    )
    retry_config: Dict[str, Any] = Field(
        default_factory=dict, description="Retry configuration"
    )
    templates: Dict[str, int] = Field(default_factory=dict, description="Template IDs")
    last_tested_at: Optional[datetime] = Field(
        None, description="When settings were last tested"
    )
    test_status: Optional[str] = Field(None, description="Last test status")
    created_by: Optional[int] = Field(
        None, description="ID of the user who created the settings"
    )
    created_by_name: Optional[str] = Field(
        None, description="Name of the user who created the settings"
    )
    created_at: datetime = Field(..., description="When the settings were created")
    updated_at: datetime = Field(..., description="When the settings were last updated")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional settings metadata"
    )


class PaginationMetadataDTO(BaseModel):
    """Pagination metadata for list responses."""

    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")


class NotificationSettingsListResponseDTO(BaseModel, Generic[T]):
    """DTO for paginated list of notification settings."""

    items: List[T] = Field(..., description="List of notification settings")
    pagination: PaginationMetadataDTO = Field(..., description="Pagination metadata")


class CreateNotificationSettingsResponseDTO(BaseModel):
    """Response DTO for creating notification settings."""

    id: int = Field(..., description="The ID of the created settings")
    status: str = Field(..., description="Creation status")
    message: str = Field(..., description="Status message")
    created_at: datetime = Field(..., description="When the settings were created")


class UpdateNotificationSettingsResponseDTO(BaseModel):
    """Response DTO for updating notification settings."""

    id: int = Field(..., description="The ID of the updated settings")
    status: str = Field(..., description="Update status")
    message: str = Field(..., description="Status message")
    updated_at: datetime = Field(..., description="When the settings were updated")


class DeleteNotificationSettingsResponseDTO(BaseModel):
    """Response DTO for deleting notification settings."""

    id: int = Field(..., description="The ID of the deleted settings")
    status: str = Field(..., description="Deletion status")
    message: str = Field(..., description="Status message")
    deleted_at: datetime = Field(..., description="When the settings were deleted")


class TestNotificationSettingsResponseDTO(BaseModel):
    """Response DTO for testing notification settings."""

    settings_id: int = Field(..., description="Settings ID")
    status: str = Field(..., description="Test status")
    message: str = Field(..., description="Status message")
    test_result: Dict[str, Any] = Field(
        default_factory=dict, description="Detailed test results"
    )
    delivery_id: Optional[str] = Field(None, description="Delivery provider ID")
    tested_at: datetime = Field(..., description="When the settings were tested")


class NotificationSettingsStatsResponseDTO(BaseModel):
    """DTO for notification settings statistics."""

    total_settings: int = Field(
        ..., description="Total number of notification settings"
    )
    settings_by_type: Dict[str, int] = Field(
        ..., description="Count of settings by type"
    )
    settings_by_scope: Dict[str, int] = Field(
        ..., description="Count of settings by scope"
    )
    enabled_settings: int = Field(..., description="Number of enabled settings")
    disabled_settings: int = Field(..., description="Number of disabled settings")
    settings_timeline: Dict[str, int] = Field(
        ..., description="Settings creation timeline"
    )
    last_updated: datetime = Field(
        ..., description="When the statistics were last updated"
    )
