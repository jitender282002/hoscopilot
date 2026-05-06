"""Request DTOs for Notification Events API."""

from datetime import datetime
from typing import Optional, Dict, Any

from pydantic import BaseModel, Field, field_validator


class ListNotificationEventsDTO(BaseModel):
    """DTO for listing notification events with filtering and pagination."""

    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )
    notification_rule_id: Optional[int] = Field(
        None, description="Filter by notification rule ID"
    )
    event_type: Optional[str] = Field(None, description="Filter by event type")
    status: Optional[str] = Field(None, description="Filter by event status")
    priority: Optional[str] = Field(None, description="Filter by priority")
    start_date: Optional[datetime] = Field(
        None, description="Filter events after this date"
    )
    end_date: Optional[datetime] = Field(
        None, description="Filter events before this date"
    )
    organization_id: Optional[int] = Field(
        None, description="Filter by organization ID"
    )
    search: Optional[str] = Field(None, description="Search in event title or message")

    @field_validator("search")
    @classmethod
    def validate_search(cls, v):
        if v and len(v) < 3:
            raise ValueError("Search term must be at least 3 characters")
        return v


class GetNotificationEventDTO(BaseModel):
    """DTO for retrieving a specific notification event."""

    event_id: int = Field(..., description="Event ID")
    include_details: bool = Field(True, description="Include event details")
    include_history: bool = Field(True, description="Include event history")
    include_metadata: bool = Field(True, description="Include event metadata")


class CreateNotificationEventDTO(BaseModel):
    """DTO for creating a new notification event."""

    title: str = Field(..., description="Event title")
    message: str = Field(..., description="Event message")
    event_type: str = Field(..., description="Event type")
    priority: str = Field("medium", description="Event priority")
    notification_rule_id: Optional[int] = Field(
        None, description="Associated notification rule ID"
    )
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Event metadata")
    context: Dict[str, Any] = Field(default_factory=dict, description="Event context")
    scheduled_at: Optional[datetime] = Field(
        None, description="Scheduled delivery time"
    )
    expires_at: Optional[datetime] = Field(None, description="Event expiration time")
    organization_id: Optional[int] = Field(None, description="Organization ID")

    @field_validator("title")
    @classmethod
    def validate_title(cls, v):
        if not v or not v.strip():
            raise ValueError("Title cannot be empty")
        if len(v) > 200:
            raise ValueError("Title too long (max 200 characters)")
        return v.strip()

    @field_validator("message")
    @classmethod
    def validate_message(cls, v):
        if not v or not v.strip():
            raise ValueError("Message cannot be empty")
        if len(v) > 2000:
            raise ValueError("Message too long (max 2000 characters)")
        return v.strip()


class UpdateNotificationEventDTO(BaseModel):
    """DTO for updating a notification event."""

    title: Optional[str] = Field(None, description="Updated event title")
    message: Optional[str] = Field(None, description="Updated event message")
    priority: Optional[str] = Field(None, description="Updated event priority")
    metadata: Optional[Dict[str, Any]] = Field(
        None, description="Updated event metadata"
    )
    context: Optional[Dict[str, Any]] = Field(None, description="Updated event context")
    scheduled_at: Optional[datetime] = Field(
        None, description="Updated scheduled delivery time"
    )
    expires_at: Optional[datetime] = Field(
        None, description="Updated event expiration time"
    )

    @field_validator("title")
    @classmethod
    def validate_title(cls, v):
        if v is not None:
            if not v or not v.strip():
                raise ValueError("Title cannot be empty")
            if len(v) > 200:
                raise ValueError("Title too long (max 200 characters)")
            return v.strip()
        return v

    @field_validator("message")
    @classmethod
    def validate_message(cls, v):
        if v is not None:
            if not v or not v.strip():
                raise ValueError("Message cannot be empty")
            if len(v) > 2000:
                raise ValueError("Message too long (max 2000 characters)")
            return v.strip()
        return v


class DeleteNotificationEventDTO(BaseModel):
    """DTO for deleting a notification event."""

    event_id: int = Field(..., description="Event ID")
    reason: Optional[str] = Field(None, description="Reason for deletion")
    force_delete: bool = Field(
        False, description="Force delete even if event is processed"
    )

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, v):
        if v and len(v) > 500:
            raise ValueError("Reason too long (max 500 characters)")
        return v


class ProcessNotificationEventDTO(BaseModel):
    """DTO for processing a notification event."""

    event_id: int = Field(..., description="Event ID")
    action: str = Field(..., description="Processing action")
    parameters: Dict[str, Any] = Field(
        default_factory=dict, description="Processing parameters"
    )
    bypass_rules: bool = Field(False, description="Bypass notification rules")
