"""Request DTOs for Notifications API."""

from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any

from pydantic import BaseModel, Field, field_validator, ValidationInfo


class NotificationType(str, Enum):
    """Enumeration of notification types."""

    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    WEBHOOK = "webhook"
    SLACK = "slack"
    MICROSOFT_TEAMS = "microsoft_teams"
    IN_APP = "in_app"
    CUSTOM = "custom"


class NotificationStatus(str, Enum):
    """Enumeration of notification statuses."""

    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    CANCELLED = "cancelled"
    READ = "read"
    DELETED = "deleted"


class NotificationPriority(str, Enum):
    """Enumeration of notification priorities."""

    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"
    CRITICAL = "critical"


class CreateNotificationDTO(BaseModel):
    """DTO for creating a new notification."""

    notification_type: NotificationType = Field(..., description="Type of notification")
    recipient: str = Field(
        ..., description="Recipient (email, phone, webhook URL, etc.)"
    )
    organization_id: int = Field(..., description="Organization ID")
    user_id: Optional[int] = Field(None, description="User ID (if user-specific)")
    notification_rule_id: Optional[str] = Field(
        None, description="Notification rule ID"
    )
    template_id: Optional[int] = Field(None, description="Template ID")
    subject: Optional[str] = Field(None, description="Notification subject")
    content: str = Field(..., description="Notification content")
    html_content: Optional[str] = Field(None, description="HTML content (for email)")
    priority: NotificationPriority = Field(
        NotificationPriority.NORMAL, description="Notification priority"
    )
    scheduled_at: Optional[datetime] = Field(
        None, description="Scheduled delivery time"
    )
    expires_at: Optional[datetime] = Field(None, description="Expiration time")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional notification metadata"
    )

    @field_validator("recipient")
    @classmethod
    def validate_recipient(cls, v, info: ValidationInfo):
        if "notification_type" in info.data:
            notification_type = info.data["notification_type"]
            if notification_type == NotificationType.EMAIL:
                if "@" not in v:
                    raise ValueError(
                        "Recipient must be a valid email address for email notifications"
                    )
            elif notification_type == NotificationType.SMS:
                if not v.replace("+", "").replace("-", "").replace(" ", "").isdigit():
                    raise ValueError(
                        "Recipient must be a valid phone number for SMS notifications"
                    )
            elif notification_type in [
                NotificationType.WEBHOOK,
                NotificationType.SLACK,
                NotificationType.MICROSOFT_TEAMS,
            ]:
                if not v.startswith(("http://", "https://")):
                    raise ValueError(
                        "Recipient must be a valid URL for webhook notifications"
                    )
        return v

    @field_validator("scheduled_at")
    @classmethod
    def validate_scheduled_at(cls, v):
        if v and v <= datetime.now():
            raise ValueError("Scheduled time must be in the future")
        return v

    @field_validator("expires_at")
    @classmethod
    def validate_expires_at(cls, v, info: ValidationInfo):
        if (
            v
            and "scheduled_at" in info.data
            and info.data["scheduled_at"]
            and v <= info.data["scheduled_at"]
        ):
            raise ValueError("Expiration time must be after scheduled time")
        return v

        use_enum_info.data = True


class UpdateNotificationDTO(BaseModel):
    """DTO for updating an existing notification."""

    subject: Optional[str] = Field(None, description="Notification subject")
    content: Optional[str] = Field(None, description="Notification content")
    html_content: Optional[str] = Field(None, description="HTML content (for email)")
    priority: Optional[NotificationPriority] = Field(
        None, description="Notification priority"
    )
    scheduled_at: Optional[datetime] = Field(
        None, description="Scheduled delivery time"
    )
    expires_at: Optional[datetime] = Field(None, description="Expiration time")
    metadata: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional notification metadata (will be merged with existing)",
    )

    @field_validator("scheduled_at")
    @classmethod
    def validate_scheduled_at(cls, v):
        if v and v <= datetime.now():
            raise ValueError("Scheduled time must be in the future")
        return v

    @field_validator("expires_at")
    @classmethod
    def validate_expires_at(cls, v):
        if v and v <= datetime.now():
            raise ValueError("Expiration time must be in the future")
        return v

        use_enum_info.data = True


class GetNotificationDTO(BaseModel):
    """DTO for retrieving a specific notification."""

    notification_id: str = Field(..., description="Notification ID")
    include_content: bool = Field(True, description="Include notification content")
    include_metadata: bool = Field(True, description="Include notification metadata")


class ListNotificationsDTO(BaseModel):
    """DTO for listing notifications with filtering and pagination."""

    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )
    organization_id: Optional[int] = Field(
        None, description="Filter by organization ID"
    )
    user_id: Optional[int] = Field(None, description="Filter by user ID")
    notification_type: Optional[NotificationType] = Field(
        None, description="Filter by notification type"
    )
    status: Optional[NotificationStatus] = Field(None, description="Filter by status")
    priority: Optional[NotificationPriority] = Field(
        None, description="Filter by priority"
    )
    notification_rule_id: Optional[str] = Field(
        None, description="Filter by notification rule ID"
    )
    template_id: Optional[int] = Field(None, description="Filter by template ID")
    recipient: Optional[str] = Field(None, description="Filter by recipient")
    start_date: Optional[datetime] = Field(
        None, description="Filter notifications after this date"
    )
    end_date: Optional[datetime] = Field(
        None, description="Filter notifications before this date"
    )
    search: Optional[str] = Field(None, description="Search by subject or content")

    @field_validator("end_date")
    @classmethod
    def validate_dates(cls, v, info: ValidationInfo):
        if (
            "start_date" in info.data
            and v
            and info.data["start_date"]
            and v < info.data["start_date"]
        ):
            raise ValueError("End date must be after start date")
        return v

    @field_validator("search")
    @classmethod
    def validate_search(cls, v):
        if v and len(v) < 2:
            raise ValueError("Search query must be at least 2 characters")
        return v

        use_enum_info.data = True


class DeleteNotificationDTO(BaseModel):
    """DTO for deleting a notification."""

    notification_id: str = Field(..., description="Notification ID")
    confirm: bool = Field(..., description="Confirmation flag")
    reason: Optional[str] = Field(
        None, description="Reason for deletion", max_length=500
    )

    @field_validator("confirm")
    @classmethod
    def validate_confirm(cls, v):
        if not v:
            raise ValueError("Notification deletion must be confirmed")
        return v


class SendNotificationDTO(BaseModel):
    """DTO for sending a notification immediately."""

    notification_id: str = Field(..., description="Notification ID")
    sent_by: int = Field(..., description="ID of the user sending the notification")
    force: bool = Field(False, description="Force send even if conditions are not met")
    override_recipient: Optional[str] = Field(
        None, description="Override recipient for this send"
    )


class MarkNotificationAsReadDTO(BaseModel):
    """DTO for marking a notification as read."""

    notification_id: str = Field(..., description="Notification ID")
    read_by: int = Field(..., description="ID of the user marking as read")
    read_at: Optional[datetime] = Field(
        None, description="Read timestamp (defaults to now)"
    )
