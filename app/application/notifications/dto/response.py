"""Response DTOs for Notifications API."""

from datetime import datetime
from typing import List, Optional, Dict, Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class NotificationResponseDTO(BaseModel):
    """Base DTO for notification responses."""

    id: str = Field(..., description="Unique notification ID (UUID)")
    notification_type: str = Field(..., description="Type of notification")
    status: str = Field(..., description="Notification status")
    priority: str = Field(..., description="Notification priority")
    recipient: str = Field(..., description="Recipient")
    organization_id: int = Field(..., description="Organization ID")
    organization_name: Optional[str] = Field(None, description="Organization name")
    user_id: Optional[int] = Field(None, description="User ID")
    user_name: Optional[str] = Field(None, description="User name")
    notification_rule_id: Optional[str] = Field(
        None, description="Notification rule ID"
    )
    notification_rule_name: Optional[str] = Field(
        None, description="Notification rule name"
    )
    template_id: Optional[int] = Field(None, description="Template ID")
    template_name: Optional[str] = Field(None, description="Template name")
    subject: Optional[str] = Field(None, description="Notification subject")
    content: Optional[str] = Field(None, description="Notification content")
    html_content: Optional[str] = Field(None, description="HTML content")
    scheduled_at: Optional[datetime] = Field(
        None, description="Scheduled delivery time"
    )
    sent_at: Optional[datetime] = Field(
        None, description="When the notification was sent"
    )
    delivered_at: Optional[datetime] = Field(
        None, description="When the notification was delivered"
    )
    read_at: Optional[datetime] = Field(
        None, description="When the notification was read"
    )
    failed_at: Optional[datetime] = Field(
        None, description="When the notification failed"
    )
    expires_at: Optional[datetime] = Field(None, description="Expiration time")
    retry_count: int = Field(..., description="Number of retry attempts")
    max_retries: int = Field(..., description="Maximum number of retries allowed")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    delivery_provider: Optional[str] = Field(None, description="Delivery provider used")
    delivery_id: Optional[str] = Field(None, description="Delivery provider ID")
    created_by: Optional[int] = Field(
        None, description="ID of the user who created the notification"
    )
    created_by_name: Optional[str] = Field(
        None, description="Name of the user who created the notification"
    )
    created_at: datetime = Field(..., description="When the notification was created")
    updated_at: datetime = Field(
        ..., description="When the notification was last updated"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional notification metadata"
    )


class PaginationMetadataDTO(BaseModel):
    """Pagination metadata for list responses."""

    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")


class NotificationListResponseDTO(BaseModel, Generic[T]):
    """DTO for paginated list of notifications."""

    items: List[T] = Field(..., description="List of notifications")
    pagination: PaginationMetadataDTO = Field(..., description="Pagination metadata")


class CreateNotificationResponseDTO(BaseModel):
    """Response DTO for creating a notification."""

    id: str = Field(..., description="The ID of the created notification")
    status: str = Field(..., description="Creation status")
    message: str = Field(..., description="Status message")
    created_at: datetime = Field(..., description="When the notification was created")


class UpdateNotificationResponseDTO(BaseModel):
    """Response DTO for updating a notification."""

    id: str = Field(..., description="The ID of the updated notification")
    status: str = Field(..., description="Update status")
    message: str = Field(..., description="Status message")
    updated_at: datetime = Field(..., description="When the notification was updated")


class DeleteNotificationResponseDTO(BaseModel):
    """Response DTO for deleting a notification."""

    id: str = Field(..., description="The ID of the deleted notification")
    status: str = Field(..., description="Deletion status")
    message: str = Field(..., description="Status message")
    deleted_at: datetime = Field(..., description="When the notification was deleted")


class SendNotificationResponseDTO(BaseModel):
    """Response DTO for sending a notification."""

    notification_id: str = Field(..., description="Notification ID")
    status: str = Field(..., description="Send status")
    message: str = Field(..., description="Status message")
    sent_at: datetime = Field(..., description="When the notification was sent")
    sent_by: int = Field(..., description="ID of the user who sent the notification")
    delivery_id: Optional[str] = Field(None, description="Delivery provider ID")


class MarkNotificationAsReadResponseDTO(BaseModel):
    """Response DTO for marking a notification as read."""

    notification_id: str = Field(..., description="Notification ID")
    status: str = Field(..., description="Read status")
    message: str = Field(..., description="Status message")
    read_at: datetime = Field(
        ..., description="When the notification was marked as read"
    )
    read_by: int = Field(..., description="ID of the user who marked as read")


class NotificationStatsResponseDTO(BaseModel):
    """DTO for notification statistics."""

    total_notifications: int = Field(..., description="Total number of notifications")
    notifications_by_type: Dict[str, int] = Field(
        ..., description="Count of notifications by type"
    )
    notifications_by_status: Dict[str, int] = Field(
        ..., description="Count of notifications by status"
    )
    notifications_by_priority: Dict[str, int] = Field(
        ..., description="Count of notifications by priority"
    )
    sent_notifications: int = Field(..., description="Number of sent notifications")
    delivered_notifications: int = Field(
        ..., description="Number of delivered notifications"
    )
    failed_notifications: int = Field(..., description="Number of failed notifications")
    read_notifications: int = Field(..., description="Number of read notifications")
    success_rate: float = Field(..., description="Overall delivery success rate")
    read_rate: float = Field(..., description="Overall read rate")
    avg_delivery_time_minutes: Optional[float] = Field(
        None, description="Average delivery time in minutes"
    )
    notifications_last_24h: int = Field(
        ..., description="Number of notifications in the last 24 hours"
    )
    notifications_timeline: Dict[str, int] = Field(
        ..., description="Notification creation timeline"
    )
    last_updated: datetime = Field(
        ..., description="When the statistics were last updated"
    )
