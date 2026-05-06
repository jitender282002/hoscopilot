"""Response DTOs for EHR Sync Job API."""

from datetime import datetime
from typing import List, Optional, Dict, Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class EHRSyncJobResponseDTO(BaseModel):
    """Base DTO for EHR sync job responses."""

    id: int = Field(..., description="Unique job ID")
    name: str = Field(..., description="Job name")
    description: Optional[str] = Field(None, description="Job description")
    job_type: str = Field(..., description="Type of sync job")
    status: str = Field(..., description="Job status")
    priority: str = Field(..., description="Job priority")
    integration_id: int = Field(..., description="Integration ID")
    integration_name: Optional[str] = Field(None, description="Integration name")
    organization_id: int = Field(..., description="Organization ID")
    organization_name: Optional[str] = Field(None, description="Organization name")
    data_types: List[str] = Field(
        default_factory=list, description="Types of data to sync"
    )
    progress_percentage: float = Field(..., description="Job progress percentage")
    records_processed: int = Field(..., description="Number of records processed")
    records_total: Optional[int] = Field(
        None, description="Total number of records to process"
    )
    records_failed: int = Field(..., description="Number of records that failed")
    retry_count: int = Field(..., description="Number of retries attempted")
    max_retries: int = Field(..., description="Maximum number of retries allowed")
    started_at: Optional[datetime] = Field(None, description="When the job was started")
    completed_at: Optional[datetime] = Field(
        None, description="When the job was completed"
    )
    paused_at: Optional[datetime] = Field(None, description="When the job was paused")
    resumed_at: Optional[datetime] = Field(None, description="When the job was resumed")
    stopped_at: Optional[datetime] = Field(None, description="When the job was stopped")
    next_run_at: Optional[datetime] = Field(
        None, description="When the job is scheduled to run next"
    )
    created_by: Optional[int] = Field(
        None, description="ID of the user who created the job"
    )
    created_by_name: Optional[str] = Field(
        None, description="Name of the user who created the job"
    )
    created_at: datetime = Field(..., description="When the job was created")
    updated_at: datetime = Field(..., description="When the job was last updated")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional job metadata"
    )


class PaginationMetadataDTO(BaseModel):
    """Pagination metadata for list responses."""

    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")


class EHRSyncJobListResponseDTO(BaseModel, Generic[T]):
    """DTO for paginated list of EHR sync jobs."""

    items: List[T] = Field(..., description="List of EHR sync jobs")
    pagination: PaginationMetadataDTO = Field(..., description="Pagination metadata")


class CreateEHRSyncJobResponseDTO(BaseModel):
    """Response DTO for creating an EHR sync job."""

    id: int = Field(..., description="The ID of the created job")
    status: str = Field(..., description="Creation status")
    message: str = Field(..., description="Status message")
    created_at: datetime = Field(..., description="When the job was created")


class UpdateEHRSyncJobResponseDTO(BaseModel):
    """Response DTO for updating an EHR sync job."""

    id: int = Field(..., description="The ID of the updated job")
    status: str = Field(..., description="Update status")
    message: str = Field(..., description="Status message")
    updated_at: datetime = Field(..., description="When the job was updated")


class DeleteEHRSyncJobResponseDTO(BaseModel):
    """Response DTO for deleting an EHR sync job."""

    id: int = Field(..., description="The ID of the deleted job")
    status: str = Field(..., description="Deletion status")
    message: str = Field(..., description="Status message")
    deleted_at: datetime = Field(..., description="When the job was deleted")


class StartEHRSyncJobResponseDTO(BaseModel):
    """Response DTO for starting an EHR sync job."""

    job_id: int = Field(..., description="Job ID")
    status: str = Field(..., description="Start status")
    message: str = Field(..., description="Status message")
    started_at: datetime = Field(..., description="When the job was started")
    started_by: int = Field(..., description="ID of the user who started the job")


class StopEHRSyncJobResponseDTO(BaseModel):
    """Response DTO for stopping an EHR sync job."""

    job_id: int = Field(..., description="Job ID")
    status: str = Field(..., description="Stop status")
    message: str = Field(..., description="Status message")
    stopped_at: datetime = Field(..., description="When the job was stopped")
    stopped_by: int = Field(..., description="ID of the user who stopped the job")
    final_progress: float = Field(..., description="Final progress percentage")


class PauseEHRSyncJobResponseDTO(BaseModel):
    """Response DTO for pausing an EHR sync job."""

    job_id: int = Field(..., description="Job ID")
    status: str = Field(..., description="Pause status")
    message: str = Field(..., description="Status message")
    paused_at: datetime = Field(..., description="When the job was paused")
    paused_by: int = Field(..., description="ID of the user who paused the job")
    progress_at_pause: float = Field(..., description="Progress percentage when paused")


class ResumeEHRSyncJobResponseDTO(BaseModel):
    """Response DTO for resuming an EHR sync job."""

    job_id: int = Field(..., description="Job ID")
    status: str = Field(..., description="Resume status")
    message: str = Field(..., description="Status message")
    resumed_at: datetime = Field(..., description="When the job was resumed")
    resumed_by: int = Field(..., description="ID of the user who resumed the job")


class RetryEHRSyncJobResponseDTO(BaseModel):
    """Response DTO for retrying an EHR sync job."""

    job_id: int = Field(..., description="Job ID")
    status: str = Field(..., description="Retry status")
    message: str = Field(..., description="Status message")
    retried_at: datetime = Field(..., description="When the job was retried")
    retried_by: int = Field(..., description="ID of the user who retried the job")
    retry_count: int = Field(..., description="New retry count")


class EHRSyncJobStatsResponseDTO(BaseModel):
    """DTO for EHR sync job statistics."""

    total_jobs: int = Field(..., description="Total number of sync jobs")
    jobs_by_type: Dict[str, int] = Field(..., description="Count of jobs by type")
    jobs_by_status: Dict[str, int] = Field(..., description="Count of jobs by status")
    jobs_by_priority: Dict[str, int] = Field(
        ..., description="Count of jobs by priority"
    )
    running_jobs: int = Field(..., description="Number of running jobs")
    completed_jobs: int = Field(..., description="Number of completed jobs")
    failed_jobs: int = Field(..., description="Number of failed jobs")
    avg_completion_time_minutes: Optional[float] = Field(
        None, description="Average completion time in minutes"
    )
    total_records_processed: int = Field(
        ..., description="Total records processed across all jobs"
    )
    success_rate: float = Field(..., description="Overall success rate percentage")
    jobs_last_24h: int = Field(..., description="Number of jobs in the last 24 hours")
    jobs_timeline: Dict[str, int] = Field(..., description="Job creation timeline")
    last_updated: datetime = Field(
        ..., description="When the statistics were last updated"
    )
