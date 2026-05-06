"""Request DTOs for Notification Settings API."""

from enum import Enum
from typing import Optional, Dict, Any

from pydantic import BaseModel, Field, field_validator, ConfigDict, ValidationInfo


class NotificationSettingsType(str, Enum):
    """Enumeration of notification settings types."""

    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    WEBHOOK = "webhook"
    SLACK = "slack"
    MICROSOFT_TEAMS = "microsoft_teams"
    IN_APP = "in_app"
    CUSTOM = "custom"


class NotificationSettingsScope(str, Enum):
    """Enumeration of notification settings scopes."""

    GLOBAL = "global"
    ORGANIZATION = "organization"
    USER = "user"
    SYSTEM = "system"


class CreateNotificationSettingsDTO(BaseModel):
    """DTO for creating new notification settings."""

    settings_type: NotificationSettingsType = Field(
        ..., description="Type of notification settings"
    )
    scope: NotificationSettingsScope = Field(
        NotificationSettingsScope.ORGANIZATION, description="Settings scope"
    )
    organization_id: Optional[int] = Field(
        None, description="Organization ID (if not global)"
    )
    user_id: Optional[int] = Field(None, description="User ID (if user-specific)")
    is_enabled: bool = Field(
        True, description="Whether notifications of this type are enabled"
    )
    configuration: Dict[str, Any] = Field(
        ..., description="Configuration settings for the notification type"
    )
    rate_limits: Dict[str, Any] = Field(
        default_factory=lambda: {"max_per_hour": 100, "max_per_day": 1000},
        description="Rate limiting configuration",
    )
    retry_config: Dict[str, Any] = Field(
        default_factory=lambda: {"max_retries": 3, "retry_delay": 300},
        description="Retry configuration",
    )
    templates: Dict[str, int] = Field(
        default_factory=dict,
        description="Template IDs for different notification types",
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional settings metadata"
    )

    @field_validator("configuration")
    @classmethod
    def validate_configuration(cls, v, info: ValidationInfo):
        if "settings_type" in info.data:
            settings_type = info.data["settings_type"]
            if settings_type == NotificationSettingsType.EMAIL:
                required_fields = [
                    "smtp_host",
                    "smtp_port",
                    "smtp_username",
                    "smtp_password",
                ]
                for field in required_fields:
                    if field not in v:
                        raise ValueError(f"Email settings require {field}")
            elif settings_type == NotificationSettingsType.SMS:
                required_fields = ["provider", "api_key", "from_number"]
                for field in required_fields:
                    if field not in v:
                        raise ValueError(f"SMS settings require {field}")
            elif settings_type in [
                NotificationSettingsType.WEBHOOK,
                NotificationSettingsType.SLACK,
                NotificationSettingsType.MICROSOFT_TEAMS,
            ]:
                if "webhook_url" not in v:
                    raise ValueError(f"{settings_type} settings require webhook_url")
        return v

        use_enum_info.data = True


class UpdateNotificationSettingsDTO(BaseModel):
    """DTO for updating existing notification settings."""

    is_enabled: Optional[bool] = Field(
        None, description="Whether notifications of this type are enabled"
    )
    configuration: Optional[Dict[str, Any]] = Field(
        None, description="Configuration settings (will replace existing)"
    )
    rate_limits: Optional[Dict[str, Any]] = Field(
        None, description="Rate limiting configuration (will replace existing)"
    )
    retry_config: Optional[Dict[str, Any]] = Field(
        None, description="Retry configuration (will replace existing)"
    )
    templates: Optional[Dict[str, int]] = Field(
        None, description="Template IDs (will replace existing)"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        None, description="Additional settings metadata (will be merged with existing)"
    )


class GetNotificationSettingsDTO(BaseModel):
    """DTO for retrieving specific notification settings."""

    settings_id: int = Field(..., description="Settings ID")
    include_config: bool = Field(True, description="Include configuration")
    include_metadata: bool = Field(True, description="Include metadata")


class ListNotificationSettingsDTO(BaseModel):
    """DTO for listing notification settings with filtering and pagination."""

    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )
    organization_id: Optional[int] = Field(
        None, description="Filter by organization ID"
    )
    user_id: Optional[int] = Field(None, description="Filter by user ID")
    settings_type: Optional[NotificationSettingsType] = Field(
        None, description="Filter by settings type"
    )
    scope: Optional[NotificationSettingsScope] = Field(
        None, description="Filter by scope"
    )
    is_enabled: Optional[bool] = Field(None, description="Filter by enabled status")

    model_config = ConfigDict(use_enum_values=True)


class DeleteNotificationSettingsDTO(BaseModel):
    """DTO for deleting notification settings."""

    settings_id: int = Field(..., description="Settings ID")
    confirm: bool = Field(..., description="Confirmation flag")
    reason: Optional[str] = Field(
        None, description="Reason for deletion", max_length=500
    )

    @field_validator("confirm")
    @classmethod
    def validate_confirm(cls, v):
        if not v:
            raise ValueError("Settings deletion must be confirmed")
        return v


class TestNotificationSettingsDTO(BaseModel):
    """DTO for testing notification settings."""

    settings_id: int = Field(..., description="Settings ID")
    test_recipient: str = Field(..., description="Test recipient")
    test_message: str = Field(..., description="Test message")
