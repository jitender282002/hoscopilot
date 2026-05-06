"""Response DTOs for Security Logs API."""

from datetime import datetime
from typing import List, Optional, Dict, Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class SecurityLogResponseDTO(BaseModel):
    """Base DTO for security log responses."""

    id: int = Field(..., description="Unique security log ID")
    level: str = Field(..., description="Security log level")
    category: str = Field(..., description="Security log category")
    action: str = Field(..., description="Security log action")
    user_id: Optional[int] = Field(None, description="User ID")
    user_name: Optional[str] = Field(None, description="User name")
    organization_id: Optional[int] = Field(None, description="Organization ID")
    organization_name: Optional[str] = Field(None, description="Organization name")
    ip_address: Optional[str] = Field(None, description="IP address")
    user_agent: Optional[str] = Field(None, description="User agent string")
    resource: Optional[str] = Field(None, description="Resource being accessed")
    resource_id: Optional[str] = Field(None, description="Resource ID")
    description: str = Field(..., description="Log description")
    details: Dict[str, Any] = Field(
        default_factory=dict, description="Additional log details"
    )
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


class SecurityLogListResponseDTO(BaseModel, Generic[T]):
    """DTO for paginated list of security logs."""

    items: List[T] = Field(..., description="List of security logs")
    pagination: PaginationMetadataDTO = Field(..., description="Pagination metadata")


class CreateSecurityLogResponseDTO(BaseModel):
    """Response DTO for creating a security log entry."""

    id: int = Field(..., description="The ID of the created security log")
    status: str = Field(..., description="Creation status")
    message: str = Field(..., description="Status message")
    created_at: datetime = Field(..., description="When the security log was created")


class DeleteSecurityLogResponseDTO(BaseModel):
    """Response DTO for deleting a security log entry."""

    id: int = Field(..., description="The ID of the deleted security log")
    status: str = Field(..., description="Deletion status")
    message: str = Field(..., description="Status message")
    deleted_at: datetime = Field(..., description="When the security log was deleted")


class SearchSecurityLogsResponseDTO(BaseModel):
    """Response DTO for searching security logs."""

    query: str = Field(..., description="Search query used")
    results: List[SecurityLogResponseDTO] = Field(..., description="Search results")
    total_results: int = Field(..., description="Total number of results")
    search_time_ms: float = Field(..., description="Search time in milliseconds")
    pagination: PaginationMetadataDTO = Field(..., description="Pagination metadata")


class SecurityLogStatsResponseDTO(BaseModel):
    """DTO for security log statistics."""

    total_logs: int = Field(..., description="Total number of security logs")
    logs_by_level: Dict[str, int] = Field(..., description="Count of logs by level")
    logs_by_category: Dict[str, int] = Field(
        ..., description="Count of logs by category"
    )
    logs_by_action: Dict[str, int] = Field(..., description="Count of logs by action")
    logs_by_organization: Dict[str, int] = Field(
        ..., description="Count of logs by organization"
    )
    logs_by_user: Dict[str, int] = Field(..., description="Count of logs by user")
    unique_ip_addresses: int = Field(..., description="Number of unique IP addresses")
    unique_users: int = Field(..., description="Number of unique users")
    critical_alerts: int = Field(..., description="Number of critical alerts")
    security_incidents: int = Field(..., description="Number of security incidents")
    failed_logins: int = Field(..., description="Number of failed login attempts")
    successful_logins: int = Field(
        ..., description="Number of successful login attempts"
    )
    logs_last_24h: int = Field(..., description="Number of logs in the last 24 hours")
    logs_last_7d: int = Field(..., description="Number of logs in the last 7 days")
    logs_last_30d: int = Field(..., description="Number of logs in the last 30 days")
    logs_timeline: Dict[str, int] = Field(..., description="Log creation timeline")
    top_ip_addresses: List[Dict[str, Any]] = Field(
        default_factory=list, description="Top IP addresses by activity"
    )
    top_users: List[Dict[str, Any]] = Field(
        default_factory=list, description="Top users by activity"
    )
    last_updated: datetime = Field(
        ..., description="When the statistics were last updated"
    )
