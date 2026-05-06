"""Request DTOs for Audit Logs API."""

from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any

from pydantic import BaseModel, Field, field_validator, ConfigDict, ValidationInfo


class AuditLogLevel(str, Enum):
    """Enumeration of audit log levels."""

    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AuditLogCategory(str, Enum):
    """Enumeration of audit log categories."""

    USER_ACTION = "user_action"
    SYSTEM_EVENT = "system_event"
    DATA_CHANGE = "data_change"
    SECURITY_EVENT = "security_event"
    COMPLIANCE = "compliance"
    PERFORMANCE = "performance"
    BUSINESS_LOGIC = "business_logic"
    INTEGRATION = "integration"
    ADMIN_ACTION = "admin_action"
    API_CALL = "api_call"


class AuditLogAction(str, Enum):
    """Enumeration of audit log actions."""

    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    READ = "read"
    LOGIN = "login"
    LOGOUT = "logout"
    EXPORT = "export"
    IMPORT = "import"
    APPROVE = "approve"
    REJECT = "reject"
    SEND = "send"
    RECEIVE = "receive"
    EXECUTE = "execute"
    CANCEL = "cancel"
    ARCHIVE = "archive"
    RESTORE = "restore"


class CreateAuditLogDTO(BaseModel):
    """DTO for creating a new audit log entry."""

    level: AuditLogLevel = Field(..., description="Audit log level")
    category: AuditLogCategory = Field(..., description="Audit log category")
    action: AuditLogAction = Field(..., description="Audit log action")
    user_id: Optional[int] = Field(None, description="User ID (if applicable)")
    organization_id: Optional[int] = Field(None, description="Organization ID")
    resource_type: Optional[str] = Field(None, description="Type of resource affected")
    resource_id: Optional[str] = Field(None, description="ID of resource affected")
    description: str = Field(..., description="Log description")
    details: Dict[str, Any] = Field(
        default_factory=dict, description="Additional log details"
    )
    old_info_data: Optional[Dict[str, Any]] = Field(
        None, description="Old info data before change"
    )
    new_info_data: Optional[Dict[str, Any]] = Field(
        None, description="New info data after change"
    )
    ip_address: Optional[str] = Field(None, description="IP address")
    user_agent: Optional[str] = Field(None, description="User agent string")
    session_id: Optional[str] = Field(None, description="Session ID")
    request_id: Optional[str] = Field(None, description="Request ID")
    correlation_id: Optional[str] = Field(None, description="Correlation ID")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )

    @field_validator("description")
    @classmethod
    def validate_description(cls, v):
        if len(v) < 10:
            raise ValueError("Description must be at least 10 characters")
        return v

    @field_validator("ip_address")
    @classmethod
    def validate_ip_address(cls, v):
        if v:
            # Basic IP validation - could be enhanced with proper IP validation library
            parts = v.split(".")
            if len(parts) != 4 or not all(
                part.isdigit() and 0 <= int(part) <= 255 for part in parts
            ):
                raise ValueError("Invalid IP address format")
        return v

    model_config = ConfigDict(use_enum_values=True)


class GetAuditLogDTO(BaseModel):
    """DTO for retrieving a specific audit log entry."""

    log_id: int = Field(..., description="Audit log ID")
    include_details: bool = Field(True, description="Include log details")
    include_metadata: bool = Field(True, description="Include log metadata")


class ListAuditLogsDTO(BaseModel):
    """DTO for listing audit logs with filtering and pagination."""

    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )
    organization_id: Optional[int] = Field(
        None, description="Filter by organization ID"
    )
    user_id: Optional[int] = Field(None, description="Filter by user ID")
    level: Optional[AuditLogLevel] = Field(None, description="Filter by log level")
    category: Optional[AuditLogCategory] = Field(None, description="Filter by category")
    action: Optional[AuditLogAction] = Field(None, description="Filter by action")
    resource_type: Optional[str] = Field(None, description="Filter by resource type")
    resource_id: Optional[str] = Field(None, description="Filter by resource ID")
    ip_address: Optional[str] = Field(None, description="Filter by IP address")
    session_id: Optional[str] = Field(None, description="Filter by session ID")
    start_date: Optional[datetime] = Field(
        None, description="Filter logs after this date"
    )
    end_date: Optional[datetime] = Field(
        None, description="Filter logs before this date"
    )
    search: Optional[str] = Field(None, description="Search by description")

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

    model_config = ConfigDict(use_enum_values=True)


class DeleteAuditLogDTO(BaseModel):
    """DTO for deleting an audit log entry."""

    log_id: int = Field(..., description="Audit log ID")
    confirm: bool = Field(..., description="Confirmation flag")
    reason: Optional[str] = Field(
        None, description="Reason for deletion", max_length=500
    )

    @field_validator("confirm")
    @classmethod
    def validate_confirm(cls, v):
        if not v:
            raise ValueError("Audit log deletion must be confirmed")
        return v


class SearchAuditLogsDTO(BaseModel):
    """DTO for advanced search of audit logs."""

    query: str = Field(..., description="Search query")
    filters: Dict[str, Any] = Field(
        default_factory=dict, description="Additional search filters"
    )
    organization_id: Optional[int] = Field(
        None, description="Filter by organization ID"
    )
    user_id: Optional[int] = Field(None, description="Filter by user ID")
    start_date: Optional[datetime] = Field(
        None, description="Filter logs after this date"
    )
    end_date: Optional[datetime] = Field(
        None, description="Filter logs before this date"
    )
    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )

    @field_validator("query")
    @classmethod
    def validate_query(cls, v):
        if len(v) < 3:
            raise ValueError("Search query must be at least 3 characters")
        return v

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
