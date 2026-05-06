"""Request DTOs for EHR Raw Data API."""

from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any, Union

from pydantic import BaseModel, Field, field_validator, ValidationInfo


class EHRRawDataStatus(str, Enum):
    """Enumeration of EHR raw data statuses."""

    PENDING = "pending"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"
    ARCHIVED = "archived"
    DELETED = "deleted"


class EHRRawDataType(str, Enum):
    """Enumeration of EHR raw data types."""

    HL7_V2 = "hl7_v2"
    HL7_V3 = "hl7_v3"
    FHIR = "fhir"
    DICOM = "dicom"
    CDA = "cda"
    CCD = "ccd"
    XML = "xml"
    JSON = "json"
    CSV = "csv"
    TXT = "txt"
    BINARY = "binary"
    CUSTOM = "custom"


class EHRRawDataSource(str, Enum):
    """Enumeration of EHR raw data sources."""

    EHR_SYSTEM = "ehr_system"
    EMR_SYSTEM = "emr_system"
    HIS_SYSTEM = "his_system"
    LIS_SYSTEM = "lis_system"
    RIS_SYSTEM = "ris_system"
    PACS_SYSTEM = "pacs_system"
    API_ENDPOINT = "api_endpoint"
    FILE_UPLOAD = "file_upload"
    DATABASE_EXPORT = "database_export"
    MANUAL_ENTRY = "manual_entry"
    INTEGRATION = "integration"


class CreateEHRRawDataDTO(BaseModel):
    """DTO for creating new EHR raw data."""

    data_type: EHRRawDataType = Field(..., description="Type of raw data")
    source: EHRRawDataSource = Field(..., description="Source of the raw data")
    source_id: Optional[str] = Field(None, description="Source system ID")
    integration_id: Optional[int] = Field(
        None, description="Integration ID (if from integration)"
    )
    organization_id: int = Field(..., description="Organization ID")
    patient_id: Optional[str] = Field(None, description="Patient ID")
    encounter_id: Optional[str] = Field(None, description="Encounter ID")
    provider_id: Optional[str] = Field(None, description="Provider ID")
    data_content: Union[str, bytes, Dict[str, Any]] = Field(
        ..., description="Raw data content"
    )
    file_name: Optional[str] = Field(None, description="Original file name")
    file_size: Optional[int] = Field(None, description="File size in bytes")
    mime_type: Optional[str] = Field(None, description="MIME type of the data")
    encoding: Optional[str] = Field("utf-8", description="Data encoding")
    checksum: Optional[str] = Field(
        None, description="Data checksum for integrity verification"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata about the raw data"
    )

    @field_validator("data_content")
    @classmethod
    def validate_data_content(cls, v, info: ValidationInfo):
        if "data_type" in info.data:
            data_type = info.data["data_type"]
            if data_type in [
                EHRRawDataType.HL7_V2,
                EHRRawDataType.HL7_V3,
                EHRRawDataType.CDA,
                EHRRawDataType.CCD,
                EHRRawDataType.XML,
                EHRRawDataType.JSON,
                EHRRawDataType.CSV,
                EHRRawDataType.TXT,
            ]:
                if not isinstance(v, str):
                    raise ValueError(
                        f"Data content must be a string for {data_type} type"
                    )
            elif data_type == EHRRawDataType.BINARY:
                if not isinstance(v, bytes):
                    raise ValueError("Data content must be bytes for BINARY type")
        return v

    @field_validator("file_size")
    @classmethod
    def validate_file_size(cls, v):
        if v is not None and v < 0:
            raise ValueError("File size cannot be negative")
        return v

        use_enum_info.data = True


class GetEHRRawDataDTO(BaseModel):
    """DTO for retrieving specific EHR raw data."""

    data_id: int = Field(..., description="Raw data ID")
    include_content: bool = Field(True, description="Include raw data content")
    include_metadata: bool = Field(True, description="Include metadata")
    include_processing_info: bool = Field(
        False, description="Include processing information"
    )


class ListEHRRawDataDTO(BaseModel):
    """DTO for listing EHR raw data with filtering and pagination."""

    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )
    organization_id: int = Field(..., description="Organization ID")
    data_type: Optional[EHRRawDataType] = Field(None, description="Filter by data type")
    source: Optional[EHRRawDataSource] = Field(None, description="Filter by source")
    status: Optional[EHRRawDataStatus] = Field(None, description="Filter by status")
    integration_id: Optional[int] = Field(None, description="Filter by integration ID")
    patient_id: Optional[str] = Field(None, description="Filter by patient ID")
    encounter_id: Optional[str] = Field(None, description="Filter by encounter ID")
    provider_id: Optional[str] = Field(None, description="Filter by provider ID")
    start_date: Optional[datetime] = Field(
        None, description="Filter data after this date"
    )
    end_date: Optional[datetime] = Field(
        None, description="Filter data before this date"
    )
    search: Optional[str] = Field(None, description="Search by file name or metadata")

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


class DeleteEHRRawDataDTO(BaseModel):
    """DTO for deleting EHR raw data."""

    data_id: int = Field(..., description="Raw data ID")
    confirm: bool = Field(..., description="Confirmation flag")
    reason: Optional[str] = Field(
        None, description="Reason for deletion", max_length=500
    )

    @field_validator("confirm")
    @classmethod
    def validate_confirm(cls, v):
        if not v:
            raise ValueError("Raw data deletion must be confirmed")
        return v


class ProcessEHRRawDataDTO(BaseModel):
    """DTO for processing EHR raw data."""

    data_id: int = Field(..., description="Raw data ID")
    processing_type: str = Field(
        "standard", description="Type of processing to perform"
    )
    processing_options: Dict[str, Any] = Field(
        default_factory=dict, description="Processing options"
    )
    dry_run: bool = Field(False, description="Dry run (don't actually process)")

    @field_validator("processing_type")
    @classmethod
    def validate_processing_type(cls, v):
        allowed_types = [
            "standard",
            "validation",
            "transformation",
            "extraction",
            "enrichment",
        ]
        if v not in allowed_types:
            raise ValueError(
                f"Processing type must be one of: {', '.join(allowed_types)}"
            )
        return v


class ValidateEHRRawDataDTO(BaseModel):
    """DTO for validating EHR raw data."""

    data_id: int = Field(..., description="Raw data ID")
    validation_type: str = Field("schema", description="Type of validation to perform")
    validation_rules: Optional[Dict[str, Any]] = Field(
        None, description="Custom validation rules"
    )

    @field_validator("validation_type")
    @classmethod
    def validate_validation_type(cls, v):
        allowed_types = ["schema", "structure", "content", "business", "compliance"]
        if v not in allowed_types:
            raise ValueError(
                f"Validation type must be one of: {', '.join(allowed_types)}"
            )
        return v


class ExportEHRRawDataDTO(BaseModel):
    """DTO for exporting EHR raw data."""

    format: str = Field("json", description="Export format (json, xml, csv, raw)")
    filters: Dict[str, Any] = Field(
        default_factory=dict, description="Filters to apply to the export"
    )
    include_content: bool = Field(True, description="Include raw data content")
    include_metadata: bool = Field(True, description="Include metadata")
    compress: bool = Field(False, description="Compress the export")

    @field_validator("format")
    @classmethod
    def validate_format(cls, v):
        if v.lower() not in ["json", "xml", "csv", "raw"]:
            raise ValueError("Format must be one of: json, xml, csv, raw")
        return v.lower()


class ArchiveEHRRawDataDTO(BaseModel):
    """DTO for archiving EHR raw data."""

    filters: Dict[str, Any] = Field(
        default_factory=dict, description="Filters to select data for archiving"
    )
    archive_before: datetime = Field(..., description="Archive data before this date")
    archive_reason: Optional[str] = Field(
        None, description="Reason for archiving", max_length=500
    )
    dry_run: bool = Field(False, description="Dry run (don't actually archive)")
