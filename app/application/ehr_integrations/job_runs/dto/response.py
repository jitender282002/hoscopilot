"""Response DTOs for Integration Job Runs API."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class JobLogEntryDTO(BaseModel):
    """DTO for job log entry."""

    timestamp: datetime = Field(..., description="Log timestamp")
    level: str = Field(..., description="Log level")
    message: str = Field(..., description="Log message")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


class JobStepDTO(BaseModel):
    """DTO for job execution step."""

    step_id: str = Field(..., description="Step identifier")
    step_name: str = Field(..., description="Step name")
    status: str = Field(..., description="Step status")
    started_at: Optional[datetime] = Field(None, description="Step start time")
    completed_at: Optional[datetime] = Field(None, description="Step completion time")
    duration_ms: Optional[int] = Field(
        None, description="Step duration in milliseconds"
    )
    error_message: Optional[str] = Field(None, description="Error message if failed")
    output: Optional[Dict[str, Any]] = Field(None, description="Step output")


class JobMetricsDTO(BaseModel):
    """DTO for job execution metrics."""

    total_steps: int = Field(..., description="Total number of steps")
    completed_steps: int = Field(..., description="Number of completed steps")
    failed_steps: int = Field(..., description="Number of failed steps")
    total_duration_ms: Optional[int] = Field(
        None, description="Total duration in milliseconds"
    )
    cpu_usage_percent: Optional[float] = Field(None, description="CPU usage percentage")
    memory_usage_mb: Optional[float] = Field(None, description="Memory usage in MB")
    records_processed: Optional[int] = Field(
        None, description="Number of records processed"
    )
    records_failed: Optional[int] = Field(None, description="Number of failed records")


class IntegrationJobRunResponseDTO(BaseModel):
    """DTO for integration job run response."""

    id: int = Field(..., description="Job run ID")
    integration_id: int = Field(..., description="Integration ID")
    job_type: str = Field(..., description="Job type")
    job_name: str = Field(..., description="Job name")
    description: Optional[str] = Field(None, description="Job description")
    status: str = Field(..., description="Job status")
    priority: int = Field(..., description="Job priority")
    config: Dict[str, Any] = Field(..., description="Job configuration")
    parameters: Dict[str, Any] = Field(..., description="Job parameters")
    scheduled_at: Optional[datetime] = Field(
        None, description="Scheduled execution time"
    )
    started_at: Optional[datetime] = Field(None, description="Actual start time")
    completed_at: Optional[datetime] = Field(None, description="Completion time")
    timeout_minutes: Optional[int] = Field(None, description="Timeout in minutes")
    retry_count: int = Field(..., description="Number of retry attempts")
    max_retries: int = Field(..., description="Maximum retry attempts")
    organization_id: Optional[int] = Field(None, description="Organization ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")
    logs: Optional[List[JobLogEntryDTO]] = Field(None, description="Job execution logs")
    metrics: Optional[JobMetricsDTO] = Field(None, description="Job execution metrics")
    steps: Optional[List[JobStepDTO]] = Field(None, description="Job execution steps")
    error_message: Optional[str] = Field(None, description="Error message if failed")


class IntegrationJobRunListResponseDTO(BaseModel):
    """DTO for paginated integration job runs response."""

    jobs: List[IntegrationJobRunResponseDTO] = Field(
        ..., description="List of job runs"
    )
    total: int = Field(..., description="Total number of job runs")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Items per page")
    pages: int = Field(..., description="Total number of pages")
    has_next: bool = Field(..., description="Whether there are more pages")
    has_prev: bool = Field(..., description="Whether there are previous pages")


class CreateIntegrationJobRunResponseDTO(BaseModel):
    """DTO for create job run response."""

    job: IntegrationJobRunResponseDTO = Field(..., description="Created job run")
    message: str = Field(..., description="Success message")


class UpdateIntegrationJobRunResponseDTO(BaseModel):
    """DTO for update job run response."""

    job: IntegrationJobRunResponseDTO = Field(..., description="Updated job run")
    message: str = Field(..., description="Success message")


class CancelIntegrationJobRunResponseDTO(BaseModel):
    """DTO for cancel job run response."""

    message: str = Field(..., description="Success message")
    job_id: int = Field(..., description="ID of canceled job run")
    canceled_at: datetime = Field(..., description="Cancellation timestamp")


class RetryIntegrationJobRunResponseDTO(BaseModel):
    """DTO for retry job run response."""

    message: str = Field(..., description="Success message")
    original_job_id: int = Field(..., description="ID of original job run")
    retry_job: IntegrationJobRunResponseDTO = Field(
        ..., description="New retry job run"
    )


class IntegrationJobRunStatsResponseDTO(BaseModel):
    """DTO for integration job runs statistics response."""

    total_jobs: int = Field(..., description="Total number of job runs")
    jobs_by_status: Dict[str, int] = Field(..., description="Job count by status")
    jobs_by_type: Dict[str, int] = Field(..., description="Job count by type")
    jobs_by_integration: Dict[str, int] = Field(
        ..., description="Job count by integration"
    )
    success_rate: float = Field(..., description="Overall success rate percentage")
    avg_duration_ms: Optional[float] = Field(
        None, description="Average duration in milliseconds"
    )
    date_range: Dict[str, datetime] = Field(..., description="Date range of jobs")
