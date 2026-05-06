"""Response DTOs for Export History API."""

from datetime import datetime
from typing import Generic
from typing import List, Optional, Dict, Any, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class ExportHistoryResponseDTO(BaseModel):
    """Base DTO for export history responses."""

    id: int = Field(..., description="Unique export ID")
    export_name: str = Field(..., description="Export name")
    export_type: str = Field(..., description="Export file type")
    status: str = Field(..., description="Export status")
    organization_id: int = Field(..., description="Organization ID")
    organization_name: Optional[str] = Field(None, description="Organization name")
    user_id: int = Field(..., description="User ID who initiated the export")
    user_name: Optional[str] = Field(
        None, description="Name of the user who initiated the export"
    )
    data_source: str = Field(..., description="Data source for the export")
    record_count: Optional[int] = Field(None, description="Number of records exported")
    file_size_bytes: Optional[int] = Field(None, description="File size in bytes")
    file_path: Optional[str] = Field(None, description="File path")
    download_url: Optional[str] = Field(None, description="Download URL")
    download_token: Optional[str] = Field(None, description="Download token")
    expires_at: Optional[datetime] = Field(None, description="When the export expires")
    started_at: Optional[datetime] = Field(
        None, description="When the export was started"
    )
    completed_at: Optional[datetime] = Field(
        None, description="When the export was completed"
    )
    cancelled_at: Optional[datetime] = Field(
        None, description="When the export was cancelled"
    )
    failed_at: Optional[datetime] = Field(None, description="When the export failed")
    retry_count: int = Field(..., description="Number of retries attempted")
    max_retries: int = Field(..., description="Maximum number of retries allowed")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    created_at: datetime = Field(..., description="When the export was created")
    updated_at: datetime = Field(..., description="When the export was last updated")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional export metadata"
    )


class PaginationMetadataDTO(BaseModel):
    """Pagination metadata for list responses."""

    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")


class ExportHistoryListResponseDTO(BaseModel, Generic[T]):
    """DTO for paginated list of export history entries."""

    items: List[T] = Field(..., description="List of export history entries")
    pagination: PaginationMetadataDTO = Field(..., description="Pagination metadata")


class CreateExportHistoryResponseDTO(BaseModel):
    """Response DTO for creating an export history entry."""

    id: int = Field(..., description="The ID of the created export")
    status: str = Field(..., description="Creation status")
    message: str = Field(..., description="Status message")
    created_at: datetime = Field(..., description="When the export was created")


class DeleteExportHistoryResponseDTO(BaseModel):
    """Response DTO for deleting an export history entry."""

    id: int = Field(..., description="The ID of the deleted export")
    status: str = Field(..., description="Deletion status")
    message: str = Field(..., description="Status message")
    deleted_at: datetime = Field(..., description="When the export was deleted")


class RetryExportResponseDTO(BaseModel):
    """Response DTO for retrying a failed export."""

    export_id: int = Field(..., description="Export ID")
    status: str = Field(..., description="Retry status")
    message: str = Field(..., description="Status message")
    retried_at: datetime = Field(..., description="When the export was retried")
    retried_by: int = Field(..., description="ID of the user who retried the export")
    retry_count: int = Field(..., description="New retry count")


class CancelExportResponseDTO(BaseModel):
    """Response DTO for canceling an export."""

    export_id: int = Field(..., description="Export ID")
    status: str = Field(..., description="Cancel status")
    message: str = Field(..., description="Status message")
    cancelled_at: datetime = Field(..., description="When the export was cancelled")
    cancelled_by: int = Field(
        ..., description="ID of the user who cancelled the export"
    )


class DownloadExportResponseDTO(BaseModel):
    """Response DTO for downloading an export file."""

    export_id: int = Field(..., description="Export ID")
    download_url: str = Field(..., description="Download URL")
    download_token: Optional[str] = Field(None, description="Download token")
    expires_at: Optional[datetime] = Field(
        None, description="When the download URL expires"
    )
    file_size_bytes: Optional[int] = Field(None, description="File size in bytes")
    file_name: str = Field(..., description="File name")
    mime_type: str = Field(..., description="MIME type of the file")


class ExportHistoryStatsResponseDTO(BaseModel):
    """DTO for export history statistics."""

    total_exports: int = Field(..., description="Total number of exports")
    exports_by_type: Dict[str, int] = Field(..., description="Count of exports by type")
    exports_by_status: Dict[str, int] = Field(
        ..., description="Count of exports by status"
    )
    exports_by_source: Dict[str, int] = Field(
        ..., description="Count of exports by data source"
    )
    completed_exports: int = Field(..., description="Number of completed exports")
    failed_exports: int = Field(..., description="Number of failed exports")
    total_file_size_bytes: int = Field(
        ..., description="Total file size of all exports"
    )
    avg_file_size_bytes: float = Field(..., description="Average file size in bytes")
    total_records_exported: int = Field(
        ..., description="Total records exported across all exports"
    )
    success_rate: float = Field(..., description="Overall success rate percentage")
    exports_last_24h: int = Field(
        ..., description="Number of exports in the last 24 hours"
    )
    exports_timeline: Dict[str, int] = Field(
        ..., description="Export creation timeline"
    )
    last_updated: datetime = Field(
        ..., description="When the statistics were last updated"
    )
