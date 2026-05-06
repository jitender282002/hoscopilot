"""Security Logs Domain Entity."""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any

from pydantic import Field, ConfigDict

from app.domain.shared.entities.base_entity import BaseEntity


class SecurityEventType(str, Enum):
    """Security event type enumeration."""
    LOGIN_ATTEMPT = "login_attempt"
    LOGOUT = "logout"
    PASSWORD_CHANGE = "password_change"
    PERMISSION_CHANGE = "permission_change"
    DATA_ACCESS = "data_access"
    DATA_MODIFICATION = "data_modification"
    ACCOUNT_LOCKED = "account_locked"
    ACCOUNT_UNLOCKED = "account_unlocked"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    ROLE_CHANGE = "role_change"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    SUSPICIOUS_IP = "suspicious_ip"


class SecurityLog(BaseEntity):
    """Security Log domain entity."""

    # Override BaseEntity.id to be UUID (str)
    id: Optional[str] = Field(None, description="Unique identifier (UUID)")

    # Actors & Context
    org_user_id: Optional[int] = Field(None, description="Org User ID (BigInt)")
    admin_id: Optional[int] = Field(None, description="Admin ID (BigInt)")
    organization_id: Optional[int] = Field(None, description="Organization ID (BigInt)")

    # Event Details
    event_type: SecurityEventType = Field(..., description="Type of security event")
    description: str = Field(..., description="Human readable description")

    # Context
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    resource: Optional[str] = None
    action: Optional[str] = None

    status: str = Field(default="success", description="success, failed, blocked")
    severity: str = Field(default="info", description="info, warning, critical")

    # Metadata (DB column is event_metadata)
    event_metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, alias="metadata")

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        use_enum_values=True
    )
