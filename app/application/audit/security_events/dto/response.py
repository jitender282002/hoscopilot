"""Response DTOs for Audit Security Event API."""

from datetime import datetime
from typing import List, Optional, Dict, Any, Generic, TypeVar

from pydantic import BaseModel, Field, ConfigDict

T = TypeVar("T")


class SecurityEventResponseDTO(BaseModel):
    """Base DTO for security event responses."""

    id: str = Field(..., description="Unique event ID (UUID)")
    title: str = Field(..., description="Event title")
    description: str = Field(..., description="Event description")
    severity: str = Field(..., description="Event severity level")
    status: str = Field(..., description="Current status of the event")
    event_type: str = Field(..., description="Type of security event")
    source: str = Field(..., description="Source of the event")
    source_ip: Optional[str] = Field(None, description="Source IP address")
    
    # Actor fields (aligned with entity)
    affected_org_user_id: Optional[int] = Field(None, description="ID of the affected org user")
    triggered_by_admin_id: Optional[int] = Field(None, description="ID of the admin who triggered the event")
    
    organization_id: Optional[int] = Field(None, description="Organization ID")
    resource_type: Optional[str] = Field(None, description="Type of resource affected")
    resource_id: Optional[str] = Field(None, description="ID of the affected resource")
    
    acknowledged: bool = Field(False, description="Whether the event has been acknowledged")
    acknowledged_by: Optional[int] = Field(None, description="ID of the user who acknowledged the event")
    acknowledged_at: Optional[datetime] = Field(None, description="When the event was acknowledged")
    acknowledgment_comment: Optional[str] = Field(None, description="Comment from the user who acknowledged the event")
    
    assignee_id: Optional[int] = Field(None, description="ID of the user assigned to investigate")
    
    created_at: datetime = Field(..., description="When the event was created")
    updated_at: Optional[datetime] = Field(None, description="When the event was last updated")
    resolved_at: Optional[datetime] = Field(None, description="When the event was resolved")
    
    event_metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata about the event")
    
    model_config = ConfigDict(from_attributes=True)


class PaginationMetadataDTO(BaseModel):
    """Pagination metadata for list responses."""

    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")


class SecurityEventListResponseDTO(BaseModel, Generic[T]):
    """DTO for paginated list of security events."""

    items: List[T] = Field(..., description="List of security events")
    pagination: PaginationMetadataDTO = Field(..., description="Pagination metadata")


class CreateSecurityEventResponseDTO(BaseModel):
    """Response DTO for creating a security event."""

    id: str = Field(..., description="The ID of the created event (UUID)")
    status: str = Field(..., description="Creation status")
    message: str = Field(..., description="Status message")
    created_at: datetime = Field(..., description="When the event was created")


class AcknowledgeSecurityEventResponseDTO(BaseModel):
    """Response DTO for acknowledging a security event."""

    event_id: str = Field(..., description="The ID of the acknowledged event (UUID)")
    status: str = Field(..., description="Acknowledgment status")
    message: str = Field(..., description="Status message")
    acknowledged_at: datetime = Field(..., description="When the event was acknowledged")
    new_status: str = Field(..., description="The new status of the event")


class SecurityEventStatsResponseDTO(BaseModel):
    """DTO for security event statistics."""

    total_events: int = Field(..., description="Total number of security events")
    events_by_severity: Dict[str, int] = Field(..., description="Count of events by severity")
    events_by_status: Dict[str, int] = Field(..., description="Count of events by status")
    events_by_type: Dict[str, int] = Field(..., description="Count of events by type")
    events_timeline: Dict[str, int] = Field(..., description="Hourly/daily counts for the selected period")
    avg_time_to_acknowledge: Optional[float] = Field(None, description="Average time to acknowledge events (in minutes)")
    avg_time_to_resolve: Optional[float] = Field(None, description="Average time to resolve events (in minutes)")
    last_updated: datetime = Field(..., description="When the statistics were last updated")


class SecurityEventAlertDTO(BaseModel):
    """DTO for security event alerts."""

    event_id: str = Field(..., description="The ID of the security event (UUID)")
    title: str = Field(..., description="Event title")
    severity: str = Field(..., description="Event severity")
    event_type: str = Field(..., description="Type of security event")
    source: str = Field(..., description="Source of the event")
    source_ip: Optional[str] = Field(None, description="Source IP address")
    created_at: datetime = Field(..., description="When the event was created")
    event_metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata about the event")
