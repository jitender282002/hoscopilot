"""Request DTOs for Audit Security Event API."""

from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any

from pydantic import BaseModel, Field, field_validator, ConfigDict, ValidationInfo


class SecurityEventSeverity(str, Enum):
    """Enumeration of security event severity levels."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class SecurityEventStatus(str, Enum):
    """Enumeration of security event statuses."""

    OPEN = "open"
    INVESTIGATING = "investigating"
    CONTAINED = "contained"
    MITIGATED = "mitigated"
    RESOLVED = "resolved"
    FALSE_POSITIVE = "false_positive"
    RISK_ACCEPTED = "risk_accepted"


class SecurityEventType(str, Enum):
    """Enumeration of security event types."""

    AUTHENTICATION = "authentication"
    AUTHORIZATION = "authorization"
    DATA_ACCESS = "data_access"
    CONFIGURATION_CHANGE = "configuration_change"
    USER_ACCOUNT = "user_account"
    SYSTEM = "system"
    NETWORK = "network"
    MALWARE = "malware"
    COMPLIANCE = "compliance"
    OTHER = "other"


class ListSecurityEventsDTO(BaseModel):
    """DTO for listing security events with filtering and pagination."""

    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )
    severity: Optional[SecurityEventSeverity] = Field(
        None, description="Filter by severity"
    )
    status: Optional[SecurityEventStatus] = Field(None, description="Filter by status")
    event_type: Optional[SecurityEventType] = Field(
        None, description="Filter by event type"
    )
    source_ip: Optional[str] = Field(None, description="Filter by source IP address")

    # Actor filters
    affected_org_user_id: Optional[int] = Field(None, description="Filter by affected org user")
    triggered_by_admin_id: Optional[int] = Field(None, description="Filter by triggering admin")

    organization_id: Optional[int] = Field(
        None, description="Filter by organization ID"
    )
    start_date: Optional[datetime] = Field(
        None, description="Filter events after this date"
    )
    end_date: Optional[datetime] = Field(
        None, description="Filter events before this date"
    )
    acknowledged: Optional[bool] = Field(
        None, description="Filter by acknowledgment status"
    )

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


class GetSecurityEventDTO(BaseModel):
    """DTO for retrieving a specific security event."""

    event_id: str = Field(..., description="Security event ID (UUID)")
    include_related: bool = Field(True, description="Include related events")
    include_raw_data: bool = Field(False, description="Include raw event data")


class CreateSecurityEventDTO(BaseModel):
    """DTO for creating a new security event."""

    title: str = Field(..., description="Event title", min_length=5, max_length=255)
    description: str = Field(..., description="Detailed description of the event")
    severity: SecurityEventSeverity = Field(..., description="Event severity")
    event_type: SecurityEventType = Field(..., description="Type of security event")
    source: str = Field(..., description="Source of the event (system, user, etc.)")
    source_ip: Optional[str] = Field(None, description="Source IP address")

    # Actor fields (aligned with AuditSecurityEvent entity)
    affected_org_user_id: Optional[int] = Field(
        None, description="ID of the affected org user"
    )
    triggered_by_admin_id: Optional[int] = Field(
        None, description="ID of the admin who triggered the event"
    )

    organization_id: Optional[int] = Field(None, description="Organization ID")
    resource_type: Optional[str] = Field(None, description="Type of resource affected")
    resource_id: Optional[str] = Field(None, description="ID of the affected resource")
    event_metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata about the event"
    )
    raw_data: Optional[Dict[str, Any]] = Field(
        None, description="Raw event data (e.g., log entries, request details)"
    )

    @field_validator("title", "description")
    @classmethod
    def validate_required_fields(cls, v, field):
        if not v or not v.strip():
            raise ValueError(f"{field.name} is required")
        return v.strip()


class SearchSecurityEventsDTO(BaseModel):
    """DTO for searching security events with advanced filtering."""

    query: str = Field(..., description="Search query string")
    fields: List[str] = Field(
        ["title", "description", "source", "event_metadata"],
        description="Fields to search in",
    )
    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )
    min_severity: Optional[SecurityEventSeverity] = Field(
        None, description="Minimum severity level to include"
    )
    start_date: Optional[datetime] = Field(
        None, description="Filter events after this date"
    )
    end_date: Optional[datetime] = Field(
        None, description="Filter events before this date"
    )

    @field_validator("query")
    @classmethod
    def validate_query(cls, v):
        if len(v) < 2:
            raise ValueError("Search query must be at least 2 characters")
        return v


class AcknowledgeSecurityEventDTO(BaseModel):
    """DTO for acknowledging a security event."""

    event_id: str = Field(..., description="Security event ID (UUID)")
    acknowledged_by: int = Field(
        ..., description="ID of the user acknowledging the event"
    )
    comment: Optional[str] = Field(
        None, description="Optional comment about the acknowledgment", max_length=1000
    )
    status: SecurityEventStatus = Field(
        SecurityEventStatus.INVESTIGATING, description="New status for the event"
    )
    assign_to: Optional[int] = Field(
        None, description="ID of the user to assign this event to"
    )

    @field_validator("comment")
    @classmethod
    def validate_comment(cls, v):
        if v and len(v.strip()) < 5:
            raise ValueError("Comment must be at least 5 characters if provided")
        return v.strip() if v else v

    model_config = ConfigDict(use_enum_values=True)
