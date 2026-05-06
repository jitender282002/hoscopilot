"""Request DTOs for EHR Sync Job API."""

from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any

from pydantic import BaseModel, Field, field_validator, ConfigDict, ValidationInfo


class EHRSyncJobStatus(str, Enum):
    """Enumeration of EHR sync job statuses."""

    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    RETRYING = "retrying"


class EHRSyncJobType(str, Enum):
    """Enumeration of EHR sync job types."""

    FULL_SYNC = "full_sync"
    INCREMENTAL_SYNC = "incremental_sync"
    DELTA_SYNC = "delta_sync"
    PATIENT_SYNC = "patient_sync"
    ENCOUNTER_SYNC = "encounter_sync"
    SCHEDULED_SYNC = "scheduled_sync"
    MANUAL_SYNC = "manual_sync"
    BACKFILL_SYNC = "backfill_sync"


class EHRSyncJobPriority(str, Enum):
    """Enumeration of EHR sync job priorities."""

    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"
    CRITICAL = "critical"


class CreateEHRSyncJobDTO(BaseModel):
    """DTO for creating a new EHR sync job."""

    name: str = Field(..., description="Job name", min_length=3, max_length=100)
    description: Optional[str] = Field(
        None, description="Job description", max_length=500
    )
    job_type: EHRSyncJobType = Field(..., description="Type of sync job")
    priority: EHRSyncJobPriority = Field(
        EHRSyncJobPriority.NORMAL, description="Job priority"
    )
    integration_id: int = Field(..., description="Integration ID")
    organization_id: int = Field(..., description="Organization ID")
    sync_config: Dict[str, Any] = Field(
        default_factory=dict, description="Synchronization configuration"
    )
    data_types: List[str] = Field(
        default_factory=list, description="Types of data to sync"
    )
    filters: Dict[str, Any] = Field(
        default_factory=dict, description="Filters for data selection"
    )
    schedule_config: Optional[Dict[str, Any]] = Field(
        None, description="Schedule configuration (if scheduled)"
    )
    retry_config: Dict[str, Any] = Field(
        default_factory=lambda: {"max_retries": 3, "retry_delay": 300},
        description="Retry configuration",
    )
    notification_config: Dict[str, Any] = Field(
        default_factory=dict, description="Notification configuration"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional job metadata"
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        if not v.replace("_", "").replace("-", "").isalnum():
            raise ValueError(
                "Name can only contain alphanumeric characters, underscores, and hyphens"
            )
        return v

    model_config = ConfigDict(use_enum_values=True)


class UpdateEHRSyncJobDTO(BaseModel):
    """DTO for updating an existing EHR sync job."""

    name: Optional[str] = Field(
        None, description="Job name", min_length=3, max_length=100
    )
    description: Optional[str] = Field(
        None, description="Job description", max_length=500
    )
    priority: Optional[EHRSyncJobPriority] = Field(None, description="Job priority")
    sync_config: Optional[Dict[str, Any]] = Field(
        None, description="Synchronization configuration (will replace existing)"
    )
    data_types: Optional[List[str]] = Field(
        None, description="Types of data to sync (will replace existing)"
    )
    filters: Optional[Dict[str, Any]] = Field(
        None, description="Filters for data selection (will replace existing)"
    )
    schedule_config: Optional[Dict[str, Any]] = Field(
        None, description="Schedule configuration (will replace existing)"
    )
    retry_config: Optional[Dict[str, Any]] = Field(
        None, description="Retry configuration (will replace existing)"
    )
    notification_config: Optional[Dict[str, Any]] = Field(
        None, description="Notification configuration (will replace existing)"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        None, description="Additional job metadata (will be merged with existing)"
    )

    model_config = ConfigDict(use_enum_values=True)


class GetEHRSyncJobDTO(BaseModel):
    """DTO for retrieving a specific EHR sync job."""

    job_id: int = Field(..., description="Job ID")
    include_config: bool = Field(True, description="Include job configuration")
    include_metadata: bool = Field(True, description="Include job metadata")
    include_stats: bool = Field(False, description="Include job statistics")


class ListEHRSyncJobsDTO(BaseModel):
    """DTO for listing EHR sync jobs with filtering and pagination."""

    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )
    organization_id: Optional[int] = Field(
        None, description="Filter by organization ID"
    )
    integration_id: Optional[int] = Field(None, description="Filter by integration ID")
    job_type: Optional[EHRSyncJobType] = Field(None, description="Filter by job type")
    status: Optional[EHRSyncJobStatus] = Field(None, description="Filter by status")
    priority: Optional[EHRSyncJobPriority] = Field(
        None, description="Filter by priority"
    )
    start_date: Optional[datetime] = Field(
        None, description="Filter jobs after this date"
    )
    end_date: Optional[datetime] = Field(
        None, description="Filter jobs before this date"
    )
    search: Optional[str] = Field(None, description="Search by name or description")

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


class DeleteEHRSyncJobDTO(BaseModel):
    """DTO for deleting an EHR sync job."""

    job_id: int = Field(..., description="Job ID")
    confirm: bool = Field(..., description="Confirmation flag")
    reason: Optional[str] = Field(
        None, description="Reason for deletion", max_length=500
    )

    @field_validator("confirm")
    @classmethod
    def validate_confirm(cls, v):
        if not v:
            raise ValueError("Job deletion must be confirmed")
        return v


class StartEHRSyncJobDTO(BaseModel):
    """DTO for starting an EHR sync job."""

    job_id: int = Field(..., description="Job ID")
    started_by: int = Field(..., description="ID of the user starting the job")
    force: bool = Field(False, description="Force start even if conditions are not met")
    override_config: Optional[Dict[str, Any]] = Field(
        None, description="Override configuration for this run"
    )


class StopEHRSyncJobDTO(BaseModel):
    """DTO for stopping an EHR sync job."""

    job_id: int = Field(..., description="Job ID")
    stopped_by: int = Field(..., description="ID of the user stopping the job")
    reason: Optional[str] = Field(
        None, description="Reason for stopping", max_length=500
    )
    force: bool = Field(
        False, description="Force stop even if job is in critical state"
    )


class PauseEHRSyncJobDTO(BaseModel):
    """DTO for pausing an EHR sync job."""

    job_id: int = Field(..., description="Job ID")
    paused_by: int = Field(..., description="ID of the user pausing the job")
    reason: Optional[str] = Field(
        None, description="Reason for pausing", max_length=500
    )
    graceful: bool = Field(
        True, description="Graceful pause (wait for current task to complete)"
    )


class ResumeEHRSyncJobDTO(BaseModel):
    """DTO for resuming an EHR sync job."""

    job_id: int = Field(..., description="Job ID")
    resumed_by: int = Field(..., description="ID of the user resuming the job")
    reason: Optional[str] = Field(
        None, description="Reason for resuming", max_length=500
    )
    override_config: Optional[Dict[str, Any]] = Field(
        None, description="Override configuration for this run"
    )


class RetryEHRSyncJobDTO(BaseModel):
    """DTO for retrying a failed EHR sync job."""

    job_id: int = Field(..., description="Job ID")
    retried_by: int = Field(..., description="ID of the user retrying the job")
    reason: Optional[str] = Field(None, description="Reason for retry", max_length=500)
    override_config: Optional[Dict[str, Any]] = Field(
        None, description="Override configuration for this run"
    )
    reset_progress: bool = Field(
        False, description="Reset progress and start from beginning"
    )
