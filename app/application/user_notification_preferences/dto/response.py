from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class NotificationPreferencesResponseDTO(BaseModel):
    """DTO for notification preferences response."""

    user_id: int = Field(..., description="ID of the user")
    user_type: str = Field(..., description="Type of user ('admin' or 'org_user')")
    send_to_dashboard: bool = Field(..., description="Send all notifications to dashboard")
    
    # Future scope fields
    send_to_email: Optional[bool] = Field(None, description="Send all notifications via email (Future scope)")
    denial_trend_enabled: Optional[bool] = Field(None, description="Enable denial trend notifications (Future scope)")
    cash_flow_enabled: Optional[bool] = Field(None, description="Enable cash flow notifications (Future scope)")
    
    created_at: datetime = Field(..., description="Timestamp of creation")
    updated_at: datetime = Field(..., description="Timestamp of last update")


class UpdateNotificationPreferencesResponseDTO(BaseModel):
    """DTO for the response after updating notification preferences."""

    success: bool = True
    message: str = "Notification preferences updated successfully"
    preferences: Optional[NotificationPreferencesResponseDTO] = Field(None, description="Updated notification preferences")
