"""Response DTOs for EHR Raw Data API."""

from datetime import datetime
from typing import List, Optional, Dict, Any, Union, Generic, TypeVar

from pydantic import BaseModel, Field, HttpUrl

T = TypeVar("T")


class EHRRawDataResponseDTO(BaseModel):
    """Base DTO for EHR raw data responses."""

    id: int = Field(..., description="Unique raw data ID")
    data_type: str = Field(..., description="Type of raw data")
    source: str = Field(..., description="Source of the raw data")
    source_id: Optional[str] = Field(None, description="Source system ID")
    integration_id: Optional[int] = Field(None, description="Integration ID")
    organization_id: int = Field(..., description="Organization ID")
    organization_name: Optional[str] = Field(None, description="Organization name")
    patient_id: Optional[str] = Field(None, description="Patient ID")
    encounter_id: Optional[str] = Field(None, description="Encounter ID")
    provider_id: Optional[str] = Field(None, description="Provider ID")
    status: str = Field(..., description="Raw data status")
    file_name: Optional[str] = Field(None, description="Original file name")
    file_size: Optional[int] = Field(None, description="File size in bytes")
    mime_type: Optional[str] = Field(None, description="MIME type of the data")
    encoding: Optional[str] = Field(None, description="Data encoding")
    checksum: Optional[str] = Field(None, description="Data checksum")
    data_content: Optional[Union[str, bytes, Dict[str, Any]]] = Field(
        None, description="Raw data content"
    )
    processing_attempts: int = Field(..., description="Number of processing attempts")
    last_processed_at: Optional[datetime] = Field(
        None, description="When the data was last processed"
    )
    processing_errors: List[str] = Field(
        default_factory=list, description="Processing errors"
    )
    created_at: datetime = Field(..., description="When the raw data was created")
    updated_at: datetime = Field(..., description="When the raw data was last updated")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata about the raw data"
    )


class PaginationMetadataDTO(BaseModel):
    """Pagination metadata for list responses."""

    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")


class EHRRawDataListResponseDTO(BaseModel, Generic[T]):
    """DTO for paginated list of EHR raw data."""

    items: List[T] = Field(..., description="List of EHR raw data entries")
    pagination: PaginationMetadataDTO = Field(..., description="Pagination metadata")


class CreateEHRRawDataResponseDTO(BaseModel):
    """Response DTO for creating EHR raw data."""

    id: int = Field(..., description="The ID of the created raw data")
    status: str = Field(..., description="Creation status")
    message: str = Field(..., description="Status message")
    created_at: datetime = Field(..., description="When the raw data was created")


class DeleteEHRRawDataResponseDTO(BaseModel):
    """Response DTO for deleting EHR raw data."""

    id: int = Field(..., description="The ID of the deleted raw data")
    status: str = Field(..., description="Deletion status")
    message: str = Field(..., description="Status message")
    deleted_at: datetime = Field(..., description="When the raw data was deleted")


class ProcessEHRRawDataResponseDTO(BaseModel):
    """Response DTO for processing EHR raw data."""

    data_id: int = Field(..., description="Raw data ID")
    processing_type: str = Field(..., description="Type of processing performed")
    status: str = Field(..., description="Processing status")
    message: str = Field(..., description="Status message")
    processing_result: Dict[str, Any] = Field(
        default_factory=dict, description="Detailed processing results"
    )
    processed_at: datetime = Field(..., description="When the data was processed")
    duration_ms: Optional[int] = Field(
        None, description="Processing duration in milliseconds"
    )
    dry_run: bool = Field(..., description="Whether this was a dry run")


class ValidateEHRRawDataResponseDTO(BaseModel):
    """Response DTO for validating EHR raw data."""

    data_id: int = Field(..., description="Raw data ID")
    validation_type: str = Field(..., description="Type of validation performed")
    is_valid: bool = Field(..., description="Whether the data is valid")
    status: str = Field(..., description="Validation status")
    message: str = Field(..., description="Status message")
    validation_result: Dict[str, Any] = Field(
        default_factory=dict, description="Detailed validation results"
    )
    validated_at: datetime = Field(..., description="When the data was validated")
    errors: List[str] = Field(default_factory=list, description="Validation errors")
    warnings: List[str] = Field(default_factory=list, description="Validation warnings")


class ExportEHRRawDataResponseDTO(BaseModel):
    """Response DTO for exporting EHR raw data."""

    export_id: str = Field(..., description="Export ID")
    status: str = Field(..., description="Export status")
    format: str = Field(..., description="Export format")
    record_count: int = Field(..., description="Number of records exported")
    download_url: Optional[HttpUrl] = Field(
        None, description="URL to download the exported file"
    )
    expires_at: Optional[datetime] = Field(
        None, description="When the download URL expires"
    )
    exported_at: datetime = Field(..., description="When the export was performed")


class ArchiveEHRRawDataResponseDTO(BaseModel):
    """Response DTO for archiving EHR raw data."""

    status: str = Field(..., description="Archive status")
    message: str = Field(..., description="Status message")
    archived_count: int = Field(..., description="Number of records archived")
    archive_id: Optional[str] = Field(None, description="Archive ID")
    archived_at: datetime = Field(..., description="When the data was archived")
    dry_run: bool = Field(..., description="Whether this was a dry run")


class EHRRawDataStatsResponseDTO(BaseModel):
    """DTO for EHR raw data statistics."""

    total_records: int = Field(..., description="Total number of raw data records")
    records_by_type: Dict[str, int] = Field(..., description="Count of records by type")
    records_by_source: Dict[str, int] = Field(
        ..., description="Count of records by source"
    )
    records_by_status: Dict[str, int] = Field(
        ..., description="Count of records by status"
    )
    total_size_bytes: int = Field(..., description="Total size of all records in bytes")
    avg_size_bytes: float = Field(..., description="Average record size in bytes")
    processed_records: int = Field(..., description="Number of processed records")
    failed_records: int = Field(..., description="Number of failed records")
    records_last_24h: int = Field(
        ..., description="Number of records in the last 24 hours"
    )
    records_timeline: Dict[str, int] = Field(
        ..., description="Record creation timeline"
    )
    last_updated: datetime = Field(
        ..., description="When the statistics were last updated"
    )
