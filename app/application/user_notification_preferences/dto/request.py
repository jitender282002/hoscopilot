from typing import Optional
from pydantic import BaseModel, Field


class UpdateNotificationPreferencesDTO(BaseModel):
    """DTO for updating user notification preferences."""

    send_to_dashboard: bool = Field(
        True,
        description="Send all notifications to dashboard (Application Settings)"
    )
    
    # Future scope - not required now
    send_to_email: Optional[bool] = Field(
        None,
        description="Send all notifications via email (Future scope - not implemented yet)"
    )
    
    denial_trend_enabled: Optional[bool] = Field(
        None,
        description="Enable denial trend notifications (Future scope - not implemented yet)"
    )
    
    cash_flow_enabled: Optional[bool] = Field(
        None,
        description="Enable cash flow notifications (Future scope - not implemented yet)"
    )


class TriggerTestNotificationDTO(BaseModel):
    """DTO for triggering a test notification."""

    title: Optional[str] = Field(
        None,
        max_length=255,
        description="Optional custom title for the test notification (default: 'Test Notification')"
    )
    
    message: Optional[str] = Field(
        None,
        max_length=5000,
        description="Optional custom message for the test notification (default: standard test message)"
    )
