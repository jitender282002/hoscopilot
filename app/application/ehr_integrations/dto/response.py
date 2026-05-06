"""Response DTOs for EHR Integration API."""

from datetime import datetime
from typing import List, Optional, Dict, Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


from app.application.base.dto.response import MaskableResponseDTO


class EHRIntegrationResponseDTO(MaskableResponseDTO):
    """Base DTO for EHR integration responses."""

    id: int = Field(..., description="Unique integration ID")
    name: str = Field(..., description="Integration name")
    display_name: str = Field(..., description="Display name")
    description: Optional[str] = Field(None, description="Integration description")
    integration_type: str = Field(..., description="Integration type")
    status: str = Field(..., description="Integration status")
    organization_id: int = Field(..., description="Organization ID")
    organization_name: Optional[str] = Field(None, description="Organization name")
    endpoint_url: Optional[str] = Field(None, description="EHR endpoint URL")
    is_bidirectional: bool = Field(
        ..., description="Whether integration is bidirectional"
    )
    auto_sync: bool = Field(..., description="Whether to auto-sync data")
    sync_interval_minutes: int = Field(..., description="Sync interval in minutes")
    retry_attempts: int = Field(..., description="Number of retry attempts")
    timeout_seconds: int = Field(..., description="Request timeout in seconds")
    last_sync_at: Optional[datetime] = Field(
        None, description="When the integration was last synced"
    )
    last_test_at: Optional[datetime] = Field(
        None, description="When the integration was last tested"
    )
    created_by: Optional[int] = Field(
        None, description="ID of the user who created the integration"
    )
    created_by_name: Optional[str] = Field(
        None, description="Name of the user who created the integration"
    )
    created_at: datetime = Field(..., description="When the integration was created")
    updated_at: datetime = Field(
        ..., description="When the integration was last updated"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional integration metadata", json_schema_extra={"mask": "json"}
    )


class PaginationMetadataDTO(BaseModel):
    """Pagination metadata for list responses."""

    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")


class EHRIntegrationListResponseDTO(MaskableResponseDTO, Generic[T]):
    """DTO for paginated list of EHR integrations."""

    items: List[T] = Field(..., description="List of EHR integrations")
    pagination: PaginationMetadataDTO = Field(..., description="Pagination metadata")


class CreateEHRIntegrationResponseDTO(BaseModel):
    """Response DTO for creating an EHR integration."""

    id: int = Field(..., description="The ID of the created integration")
    status: str = Field(..., description="Creation status")
    message: str = Field(..., description="Status message")
    created_at: datetime = Field(..., description="When the integration was created")


class UpdateEHRIntegrationResponseDTO(BaseModel):
    """Response DTO for updating an EHR integration."""

    id: int = Field(..., description="The ID of the updated integration")
    status: str = Field(..., description="Update status")
    message: str = Field(..., description="Status message")
    updated_at: datetime = Field(..., description="When the integration was updated")


class DeleteEHRIntegrationResponseDTO(BaseModel):
    """Response DTO for deleting an EHR integration."""

    id: int = Field(..., description="The ID of the deleted integration")
    status: str = Field(..., description="Deletion status")
    message: str = Field(..., description="Status message")
    deleted_at: datetime = Field(..., description="When the integration was deleted")


class TestEHRIntegrationResponseDTO(MaskableResponseDTO):
    """Response DTO for testing an EHR integration."""

    integration_id: int = Field(..., description="Integration ID")
    test_type: str = Field(..., description="Type of test performed")
    status: str = Field(..., description="Test status")
    message: str = Field(..., description="Status message")
    test_result: Dict[str, Any] = Field(
        default_factory=dict, description="Detailed test results", json_schema_extra={"mask": "json"}
    )
    tested_at: datetime = Field(..., description="When the test was performed")
    duration_ms: Optional[int] = Field(
        None, description="Test duration in milliseconds"
    )


class SyncEHRIntegrationResponseDTO(MaskableResponseDTO):
    """Response DTO for syncing an EHR integration."""

    integration_id: int = Field(..., description="Integration ID")
    sync_type: str = Field(..., description="Type of sync performed")
    status: str = Field(..., description="Sync status")
    message: str = Field(..., description="Status message")
    records_synced: int = Field(..., description="Number of records synced")
    records_failed: int = Field(
        ..., description="Number of records that failed to sync"
    )
    sync_result: Dict[str, Any] = Field(
        default_factory=dict, description="Detailed sync results", json_schema_extra={"mask": "json"}
    )
    synced_at: datetime = Field(..., description="When the sync was performed")
    duration_ms: Optional[int] = Field(
        None, description="Sync duration in milliseconds"
    )
    dry_run: bool = Field(..., description="Whether this was a dry run")


class ConfigureEHRIntegrationResponseDTO(BaseModel):
    """Response DTO for configuring an EHR integration."""

    integration_id: int = Field(..., description="Integration ID")
    config_type: str = Field(..., description="Type of configuration")
    status: str = Field(..., description="Configuration status")
    message: str = Field(..., description="Status message")
    configured_at: datetime = Field(
        ..., description="When the configuration was applied"
    )
    validate_only: bool = Field(
        ..., description="Whether this was a validation-only run"
    )


class EHRIntegrationStatsResponseDTO(BaseModel):
    """DTO for EHR integration statistics."""

    total_integrations: int = Field(..., description="Total number of EHR integrations")
    integrations_by_type: Dict[str, int] = Field(
        ..., description="Count of integrations by type"
    )
    integrations_by_status: Dict[str, int] = Field(
        ..., description="Count of integrations by status"
    )
    active_integrations: int = Field(..., description="Number of active integrations")
    bidirectional_integrations: int = Field(
        ..., description="Number of bidirectional integrations"
    )
    auto_sync_integrations: int = Field(
        ..., description="Number of auto-sync integrations"
    )
    total_syncs_last_24h: int = Field(
        ..., description="Total syncs in the last 24 hours"
    )
    failed_syncs_last_24h: int = Field(
        ..., description="Failed syncs in the last 24 hours"
    )
    avg_sync_duration_ms: Optional[float] = Field(
        None, description="Average sync duration in milliseconds"
    )
    integrations_timeline: Dict[str, int] = Field(
        ..., description="Integration creation timeline"
    )
    last_updated: datetime = Field(
        ..., description="When the statistics were last updated"
    )
