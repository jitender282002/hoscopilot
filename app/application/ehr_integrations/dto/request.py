"""Request DTOs for EHR Integration API."""

from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any

from pydantic import BaseModel, Field, HttpUrl, field_validator


class EHRIntegrationType(str, Enum):
    """Enumeration of EHR integration types."""

    HL7_V2 = "hl7_v2"
    HL7_V3 = "hl7_v3"
    FHIR = "fhir"
    DICOM = "dicom"
    API_REST = "api_rest"
    SOAP = "soap"
    DATABASE = "database"
    FILE_TRANSFER = "file_transfer"
    CUSTOM = "custom"


class EHRIntegrationStatus(str, Enum):
    """Enumeration of EHR integration statuses."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    PENDING = "pending"
    ERROR = "error"
    TESTING = "testing"
    DELETED = "deleted"


class CreateEHRIntegrationDTO(BaseModel):
    """DTO for creating a new EHR integration."""

    name: str = Field(..., description="Integration name", min_length=3, max_length=100)
    display_name: str = Field(
        ..., description="Display name", min_length=3, max_length=100
    )
    description: Optional[str] = Field(
        None, description="Integration description", max_length=500
    )
    integration_type: EHRIntegrationType = Field(..., description="Integration type")
    organization_id: int = Field(..., description="Organization ID")
    endpoint_url: Optional[HttpUrl] = Field(None, description="EHR endpoint URL")
    authentication_config: Dict[str, Any] = Field(
        default_factory=dict, description="Authentication configuration"
    )
    connection_config: Dict[str, Any] = Field(
        default_factory=dict, description="Connection configuration"
    )
    mapping_config: Dict[str, Any] = Field(
        default_factory=dict, description="Field mapping configuration"
    )
    sync_config: Dict[str, Any] = Field(
        default_factory=dict, description="Synchronization configuration"
    )
    is_bidirectional: bool = Field(
        False, description="Whether integration is bidirectional"
    )
    auto_sync: bool = Field(False, description="Whether to auto-sync data")
    sync_interval_minutes: int = Field(60, description="Sync interval in minutes", ge=1)
    retry_attempts: int = Field(3, description="Number of retry attempts", ge=0, le=10)
    timeout_seconds: int = Field(
        30, description="Request timeout in seconds", ge=1, le=300
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional integration metadata"
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        if not v.replace("_", "").replace("-", "").isalnum():
            raise ValueError(
                "Name can only contain alphanumeric characters, underscores, and hyphens"
            )
        return v.lower()

    @field_validator("sync_interval_minutes")
    @classmethod
    def validate_sync_interval(cls, v):
        if v < 1:
            raise ValueError("Sync interval must be at least 1 minute")
        return v

        use_enum_info.data = True


class UpdateEHRIntegrationDTO(BaseModel):
    """DTO for updating an existing EHR integration."""

    display_name: Optional[str] = Field(
        None, description="Display name", min_length=3, max_length=100
    )
    description: Optional[str] = Field(
        None, description="Integration description", max_length=500
    )

    endpoint_url: Optional[HttpUrl] = Field(None, description="EHR endpoint URL")
    authentication_config: Optional[Dict[str, Any]] = Field(
        None, description="Authentication configuration (will replace existing)"
    )
    connection_config: Optional[Dict[str, Any]] = Field(
        None, description="Connection configuration (will replace existing)"
    )
    mapping_config: Optional[Dict[str, Any]] = Field(
        None, description="Field mapping configuration (will replace existing)"
    )
    sync_config: Optional[Dict[str, Any]] = Field(
        None, description="Synchronization configuration (will replace existing)"
    )
    is_bidirectional: Optional[bool] = Field(
        None, description="Whether integration is bidirectional"
    )
    auto_sync: Optional[bool] = Field(None, description="Whether to auto-sync data")
    sync_interval_minutes: Optional[int] = Field(
        None, description="Sync interval in minutes", ge=1
    )
    retry_attempts: Optional[int] = Field(
        None, description="Number of retry attempts", ge=0, le=10
    )
    timeout_seconds: Optional[int] = Field(
        None, description="Request timeout in seconds", ge=1, le=300
    )
    metadata: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional integration metadata (will be merged with existing)",
    )

    @field_validator("sync_interval_minutes")
    @classmethod
    def validate_sync_interval(cls, v):
        if v is not None and v < 1:
            raise ValueError("Sync interval must be at least 1 minute")
        return v

        use_enum_info.data = True


class GetEHRIntegrationDTO(BaseModel):
    """DTO for retrieving a specific EHR integration."""

    integration_id: int = Field(..., description="Integration ID")
    include_config: bool = Field(True, description="Include integration configuration")
    include_metadata: bool = Field(True, description="Include integration metadata")
    include_stats: bool = Field(False, description="Include integration statistics")


class ListEHRIntegrationsDTO(BaseModel):
    """DTO for listing EHR integrations with filtering and pagination."""

    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )
    organization_id: Optional[int] = Field(
        None, description="Filter by organization ID"
    )
    integration_type: Optional[EHRIntegrationType] = Field(
        None, description="Filter by integration type"
    )
    status: Optional[EHRIntegrationStatus] = Field(None, description="Filter by status")
    is_bidirectional: Optional[bool] = Field(
        None, description="Filter by bidirectional integrations"
    )
    auto_sync: Optional[bool] = Field(
        None, description="Filter by auto-sync integrations"
    )
    search: Optional[str] = Field(None, description="Search by name or display name")

    @field_validator("search")
    @classmethod
    def validate_search(cls, v):
        if v and len(v) < 2:
            raise ValueError("Search query must be at least 2 characters")
        return v

        use_enum_info.data = True


class DeleteEHRIntegrationDTO(BaseModel):
    """DTO for deleting an EHR integration."""

    integration_id: int = Field(..., description="Integration ID")
    confirm: bool = Field(..., description="Confirmation flag")
    reason: Optional[str] = Field(
        None, description="Reason for deletion", max_length=500
    )

    @field_validator("confirm")
    @classmethod
    def validate_confirm(cls, v):
        if not v:
            raise ValueError("Integration deletion must be confirmed")
        return v


class TestEHRIntegrationDTO(BaseModel):
    """DTO for testing an EHR integration."""

    integration_id: int = Field(..., description="Integration ID")
    test_type: str = Field("connection", description="Type of test to perform")
    test_data: Optional[Dict[str, Any]] = Field(
        None, description="Test data for the integration"
    )

    @field_validator("test_type")
    @classmethod
    def validate_test_type(cls, v):
        allowed_types = ["connection", "authentication", "data_transfer", "sync"]
        if v not in allowed_types:
            raise ValueError(f"Test type must be one of: {', '.join(allowed_types)}")
        return v


class SyncEHRIntegrationDTO(BaseModel):
    """DTO for syncing an EHR integration."""

    integration_id: int = Field(..., description="Integration ID")
    sync_type: str = Field("full", description="Type of sync to perform")
    data_types: Optional[List[str]] = Field(
        None, description="Specific data types to sync"
    )
    date_range: Optional[Dict[str, datetime]] = Field(
        None, description="Date range for sync"
    )
    dry_run: bool = Field(False, description="Dry run (don't actually sync)")

    @field_validator("sync_type")
    @classmethod
    def validate_sync_type(cls, v):
        allowed_types = ["full", "incremental", "delta", "custom"]
        if v not in allowed_types:
            raise ValueError(f"Sync type must be one of: {', '.join(allowed_types)}")
        return v

    @field_validator("date_range")
    @classmethod
    def validate_date_range(cls, v):
        if v and "start" in v and "end" in v and v["start"] > v["end"]:
            raise ValueError("Start date must be before end date")
        return v


class ConfigureEHRIntegrationDTO(BaseModel):
    """DTO for configuring an EHR integration."""

    integration_id: int = Field(..., description="Integration ID")
    config_type: str = Field(..., description="Type of configuration")
    config_data: Dict[str, Any] = Field(..., description="Configuration data")
    validate_only: bool = Field(False, description="Only validate, don't apply")

    @field_validator("config_type")
    @classmethod
    def validate_config_type(cls, v):
        allowed_types = ["authentication", "connection", "mapping", "sync", "general"]
        if v not in allowed_types:
            raise ValueError(f"Config type must be one of: {', '.join(allowed_types)}")
        return v
