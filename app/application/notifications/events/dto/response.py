"""Response DTOs for Notification Events API."""

from datetime import datetime
from typing import List, Optional, Dict, Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class NotificationEventResponseDTO(BaseModel):
    """Base DTO for notification event responses."""

    id: int = Field(..., description="Unique event ID")
    title: str = Field(..., description="Event title")
    message: str = Field(..., description="Event message")
    event_type: str = Field(..., description="Event type")
    status: str = Field(..., description="Current status of the event")
    priority: str = Field(
        ..., description="Event priority (low, medium, high, critical)"
    )
    notification_rule_id: Optional[int] = Field(
        None, description="Associated notification rule ID"
    )
    organization_id: Optional[int] = Field(None, description="Organization ID")
    created_by: Optional[str] = Field(
        None, description="User/System that created the event"
    )
    created_at: datetime = Field(..., description="Event creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
    scheduled_at: Optional[datetime] = Field(
        None, description="Scheduled delivery time"
    )
    processed_at: Optional[datetime] = Field(
        None, description="When the event was processed"
    )
    expires_at: Optional[datetime] = Field(None, description="Event expiration time")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Event metadata")
    context: Dict[str, Any] = Field(default_factory=dict, description="Event context")


class PaginationMetadataDTO(BaseModel):
    """Pagination metadata for list responses."""

    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")


class NotificationEventListResponseDTO(BaseModel, Generic[T]):
    """DTO for paginated list of notification events."""

    items: List[T] = Field(..., description="List of notification events")
    pagination: PaginationMetadataDTO = Field(..., description="Pagination metadata")


class CreateNotificationEventResponseDTO(BaseModel):
    """Response DTO for creating a notification event."""

    id: int = Field(..., description="The ID of the created event")
    status: str = Field(..., description="Creation status")
    message: str = Field(..., description="Status message")
    scheduled_at: Optional[datetime] = Field(
        None, description="Scheduled processing time"
    )


class UpdateNotificationEventResponseDTO(BaseModel):
    """Response DTO for updating a notification event."""

    id: int = Field(..., description="The ID of the updated event")
    status: str = Field(..., description="Update status")
    message: str = Field(..., description="Status message")
    changes: Dict[str, Any] = Field(
        default_factory=dict, description="Fields that were updated"
    )


class DeleteNotificationEventResponseDTO(BaseModel):
    """Response DTO for deleting a notification event."""

    id: int = Field(..., description="The ID of the deleted event")
    status: str = Field(..., description="Deletion status")
    message: str = Field(..., description="Status message")
    deleted_at: datetime = Field(..., description="Timestamp of deletion")


class ProcessNotificationEventResponseDTO(BaseModel):
    """Response DTO for processing a notification event."""

    id: int = Field(..., description="The ID of the processed event")
    status: str = Field(..., description="Processing status")
    action: str = Field(..., description="The action that was performed")
    message: str = Field(..., description="Status message")
    processed_at: datetime = Field(..., description="When the processing completed")
    result: Optional[Dict[str, Any]] = Field(
        None, description="Processing result details"
    )


class NotificationEventStatsResponseDTO(BaseModel):
    """DTO for notification event statistics."""

    total_events: int = Field(..., description="Total number of events")
    events_by_status: Dict[str, int] = Field(
        ..., description="Count of events by status"
    )
    events_by_type: Dict[str, int] = Field(..., description="Count of events by type")
    events_by_priority: Dict[str, int] = Field(
        ..., description="Count of events by priority"
    )
    processed_last_24h: int = Field(
        ..., description="Number of events processed in the last 24 hours"
    )
    avg_processing_time_seconds: Optional[float] = Field(
        None, description="Average processing time in seconds"
    )
    last_updated: datetime = Field(
        ..., description="When the statistics were last updated"
    )
