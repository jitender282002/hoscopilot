"""Request DTOs for Security Logs API."""

from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any

from pydantic import BaseModel, Field, field_validator, ValidationInfo


class SecurityLogLevel(str, Enum):
    """Enumeration of security log levels."""

    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class SecurityLogCategory(str, Enum):
    """Enumeration of security log categories."""

    AUTHENTICATION = "authentication"
    AUTHORIZATION = "authorization"
    ACCESS_CONTROL = "access_control"
    DATA_SECURITY = "data_security"
    SYSTEM_SECURITY = "system_security"
    NETWORK_SECURITY = "network_security"
    APPLICATION_SECURITY = "application_security"
    USER_ACTIVITY = "user_activity"
    ADMIN_ACTIVITY = "admin_activity"
    SECURITY_POLICY = "security_policy"


class SecurityLogAction(str, Enum):
    """Enumeration of security log actions."""

    LOGIN = "login"
    LOGOUT = "logout"
    LOGIN_FAILED = "login_failed"
    PASSWORD_CHANGE = "password_change"
    PASSWORD_RESET = "password_reset"
    ACCOUNT_LOCKED = "account_locked"
    ACCOUNT_UNLOCKED = "account_unlocked"
    PERMISSION_GRANTED = "permission_granted"
    PERMISSION_DENIED = "permission_denied"
    ACCESS_GRANTED = "access_granted"
    ACCESS_DENIED = "access_denied"
    DATA_ACCESS = "data_access"
    DATA_MODIFICATION = "data_modification"
    CONFIGURATION_CHANGE = "configuration_change"
    SECURITY_BREACH = "security_breach"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"
    MALWARE_DETECTED = "malware_detected"
    FIREWALL_BLOCK = "firewall_block"
    API_ACCESS = "api_access"
    EXPORT_DATA = "export_data"
    IMPORT_DATA = "import_data"


class CreateSecurityLogDTO(BaseModel):
    """DTO for creating a new security log entry."""

    level: SecurityLogLevel = Field(..., description="Security log level")
    category: SecurityLogCategory = Field(..., description="Security log category")
    action: SecurityLogAction = Field(..., description="Security log action")
    user_id: Optional[int] = Field(None, description="User ID (if applicable)")
    organization_id: Optional[int] = Field(None, description="Organization ID")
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
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )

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

    @field_validator("description")
    @classmethod
    def validate_description(cls, v):
        if len(v) < 10:
            raise ValueError("Description must be at least 10 characters")
        return v

        use_enum_info.data = True


class GetSecurityLogDTO(BaseModel):
    """DTO for retrieving a specific security log entry."""

    log_id: int = Field(..., description="Security log ID")
    include_details: bool = Field(True, description="Include log details")
    include_metadata: bool = Field(True, description="Include log metadata")


class ListSecurityLogsDTO(BaseModel):
    """DTO for listing security logs with filtering and pagination."""

    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )
    organization_id: Optional[int] = Field(
        None, description="Filter by organization ID"
    )
    user_id: Optional[int] = Field(None, description="Filter by user ID")
    level: Optional[SecurityLogLevel] = Field(None, description="Filter by log level")
    category: Optional[SecurityLogCategory] = Field(
        None, description="Filter by category"
    )
    action: Optional[SecurityLogAction] = Field(None, description="Filter by action")
    ip_address: Optional[str] = Field(None, description="Filter by IP address")
    resource: Optional[str] = Field(None, description="Filter by resource")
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

        use_enum_info.data = True


class DeleteSecurityLogDTO(BaseModel):
    """DTO for deleting a security log entry."""

    log_id: int = Field(..., description="Security log ID")
    confirm: bool = Field(..., description="Confirmation flag")
    reason: Optional[str] = Field(
        None, description="Reason for deletion", max_length=500
    )

    @field_validator("confirm")
    @classmethod
    def validate_confirm(cls, v):
        if not v:
            raise ValueError("Security log deletion must be confirmed")
        return v


class SearchSecurityLogsDTO(BaseModel):
    """DTO for advanced search of security logs."""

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
