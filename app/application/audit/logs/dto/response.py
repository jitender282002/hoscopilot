"""Response DTOs for Audit Logs API."""

from datetime import datetime
from typing import List, Optional, Dict, Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


from app.application.base.dto.response import MaskableResponseDTO


class AuditLogResponseDTO(MaskableResponseDTO):
    """Base DTO for audit log responses."""

    id: int = Field(..., description="Unique audit log ID")
    level: str = Field(..., description="Audit log level")
    category: str = Field(..., description="Audit log category")
    action: str = Field(..., description="Audit log action")
    user_id: Optional[int] = Field(None, description="User ID")
    user_name: Optional[str] = Field(None, description="User name")
    organization_id: Optional[int] = Field(None, description="Organization ID")
    organization_name: Optional[str] = Field(None, description="Organization name")
    resource_type: Optional[str] = Field(None, description="Type of resource affected")
    resource_id: Optional[str] = Field(None, description="ID of resource affected")
    description: str = Field(..., description="Log description")
    details: Dict[str, Any] = Field(
        default_factory=dict, description="Additional log details", json_schema_extra={"mask": "json"}
    )
    old_values: Optional[Dict[str, Any]] = Field(
        None, description="Old values before change", json_schema_extra={"mask": "json"}
    )
    new_values: Optional[Dict[str, Any]] = Field(
        None, description="New values after change", json_schema_extra={"mask": "json"}
    )
    ip_address: Optional[str] = Field(None, description="IP address", json_schema_extra={"mask": "ip"})
    user_agent: Optional[str] = Field(None, description="User agent string")
    session_id: Optional[str] = Field(None, description="Session ID")
    request_id: Optional[str] = Field(None, description="Request ID")
    correlation_id: Optional[str] = Field(None, description="Correlation ID")
    timestamp: datetime = Field(..., description="Log timestamp")
    created_at: datetime = Field(..., description="When the log was created")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )


class PaginationMetadataDTO(BaseModel):
    """Pagination metadata for list responses."""

    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")


class AuditLogListResponseDTO(MaskableResponseDTO, Generic[T]):
    """DTO for paginated list of audit logs."""

    items: List[T] = Field(..., description="List of audit logs")
    pagination: PaginationMetadataDTO = Field(..., description="Pagination metadata")


class CreateAuditLogResponseDTO(BaseModel):
    """Response DTO for creating an audit log entry."""

    id: int = Field(..., description="The ID of the created audit log")
    status: str = Field(..., description="Creation status")
    message: str = Field(..., description="Status message")
    created_at: datetime = Field(..., description="When the audit log was created")


class DeleteAuditLogResponseDTO(BaseModel):
    """Response DTO for deleting an audit log entry."""

    id: int = Field(..., description="The ID of the deleted audit log")
    status: str = Field(..., description="Deletion status")
    message: str = Field(..., description="Status message")
    deleted_at: datetime = Field(..., description="When the audit log was deleted")


class SearchAuditLogsResponseDTO(BaseModel):
    """Response DTO for searching audit logs."""

    query: str = Field(..., description="Search query used")
    results: List[AuditLogResponseDTO] = Field(..., description="Search results")
    total_results: int = Field(..., description="Total number of results")
    search_time_ms: float = Field(..., description="Search time in milliseconds")
    pagination: PaginationMetadataDTO = Field(..., description="Pagination metadata")


class AuditLogStatsResponseDTO(BaseModel):
    """DTO for audit log statistics."""

    total_logs: int = Field(..., description="Total number of audit logs")
    logs_by_level: Dict[str, int] = Field(..., description="Count of logs by level")
    logs_by_category: Dict[str, int] = Field(
        ..., description="Count of logs by category"
    )
    logs_by_action: Dict[str, int] = Field(..., description="Count of logs by action")
    logs_by_organization: Dict[str, int] = Field(
        ..., description="Count of logs by organization"
    )
    logs_by_user: Dict[str, int] = Field(..., description="Count of logs by user")
    logs_by_resource_type: Dict[str, int] = Field(
        ..., description="Count of logs by resource type"
    )
    unique_users: int = Field(..., description="Number of unique users")
    unique_resources: int = Field(..., description="Number of unique resources")
    logs_last_24h: int = Field(..., description="Number of logs in the last 24 hours")
    logs_last_7d: int = Field(..., description="Number of logs in the last 7 days")
    logs_last_30d: int = Field(..., description="Number of logs in the last 30 days")
    logs_timeline: Dict[str, int] = Field(..., description="Log creation timeline")
    top_users: List[Dict[str, Any]] = Field(
        default_factory=list, description="Top users by activity"
    )
    top_resources: List[Dict[str, Any]] = Field(
        default_factory=list, description="Top resources by activity"
    )
    last_updated: datetime = Field(
        ..., description="When the statistics were last updated"
    )
