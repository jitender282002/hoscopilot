"""Request DTOs for Export History API."""

from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any

from pydantic import BaseModel, Field, field_validator, ValidationInfo


class ExportStatus(str, Enum):
    """Enumeration of export statuses."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    DELETED = "deleted"


class ExportType(str, Enum):
    """Enumeration of export types."""

    CSV = "csv"
    JSON = "json"
    XML = "xml"
    XLSX = "xlsx"
    PDF = "pdf"
    ZIP = "zip"
    CUSTOM = "custom"


class CreateExportHistoryDTO(BaseModel):
    """DTO for creating a new export history entry."""

    export_name: str = Field(
        ..., description="Export name", min_length=3, max_length=100
    )
    export_type: ExportType = Field(..., description="Export file type")
    organization_id: int = Field(..., description="Organization ID")
    user_id: int = Field(..., description="User ID who initiated the export")
    export_config: Dict[str, Any] = Field(
        ..., description="Export configuration parameters"
    )
    filters: Dict[str, Any] = Field(
        default_factory=dict, description="Filters applied to the export"
    )
    data_source: str = Field(..., description="Data source for the export")
    record_count: Optional[int] = Field(None, description="Expected record count")
    file_size_bytes: Optional[int] = Field(
        None, description="Expected file size in bytes"
    )
    expires_at: Optional[datetime] = Field(None, description="When the export expires")
    notification_config: Dict[str, Any] = Field(
        default_factory=dict, description="Notification configuration"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional export metadata"
    )

    @field_validator("export_name")
    @classmethod
    def validate_export_name(cls, v):
        if not v.replace("_", "").replace("-", "").isalnum():
            raise ValueError(
                "Export name can only contain alphanumeric characters, underscores, and hyphens"
            )
        return v

    @field_validator("file_size_bytes")
    @classmethod
    def validate_file_size(cls, v):
        if v is not None and v < 0:
            raise ValueError("File size cannot be negative")
        return v

        use_enum_info.data = True


class GetExportHistoryDTO(BaseModel):
    """DTO for retrieving a specific export history entry."""

    export_id: int = Field(..., description="Export ID")
    include_config: bool = Field(True, description="Include export configuration")
    include_metadata: bool = Field(True, description="Include export metadata")


class ListExportHistoryDTO(BaseModel):
    """DTO for listing export history with filtering and pagination."""

    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )
    organization_id: Optional[int] = Field(
        None, description="Filter by organization ID"
    )
    user_id: Optional[int] = Field(None, description="Filter by user ID")
    export_type: Optional[ExportType] = Field(None, description="Filter by export type")
    status: Optional[ExportStatus] = Field(None, description="Filter by status")
    data_source: Optional[str] = Field(None, description="Filter by data source")
    start_date: Optional[datetime] = Field(
        None, description="Filter exports after this date"
    )
    end_date: Optional[datetime] = Field(
        None, description="Filter exports before this date"
    )
    search: Optional[str] = Field(None, description="Search by export name")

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


class DeleteExportHistoryDTO(BaseModel):
    """DTO for deleting an export history entry."""

    export_id: int = Field(..., description="Export ID")
    confirm: bool = Field(..., description="Confirmation flag")
    reason: Optional[str] = Field(
        None, description="Reason for deletion", max_length=500
    )

    @field_validator("confirm")
    @classmethod
    def validate_confirm(cls, v):
        if not v:
            raise ValueError("Export deletion must be confirmed")
        return v


class RetryExportDTO(BaseModel):
    """DTO for retrying a failed export."""

    export_id: int = Field(..., description="Export ID")
    retried_by: int = Field(..., description="ID of the user retrying the export")
    reason: Optional[str] = Field(None, description="Reason for retry", max_length=500)
    override_config: Optional[Dict[str, Any]] = Field(
        None, description="Override configuration for this retry"
    )


class CancelExportDTO(BaseModel):
    """DTO for canceling an export."""

    export_id: int = Field(..., description="Export ID")
    cancelled_by: int = Field(..., description="ID of the user canceling the export")
    reason: Optional[str] = Field(
        None, description="Reason for cancellation", max_length=500
    )


class DownloadExportDTO(BaseModel):
    """DTO for downloading an export file."""

    export_id: int = Field(..., description="Export ID")
    download_token: Optional[str] = Field(
        None, description="Download token (if required)"
    )
