"""Request DTOs for Integration Job Runs API."""

from datetime import datetime
from typing import Optional, Dict, Any

from pydantic import BaseModel, Field, field_validator, ValidationInfo


class ListIntegrationJobRunsDTO(BaseModel):
    """DTO for listing integration job runs with filtering and pagination."""

    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )
    integration_id: Optional[int] = Field(None, description="Filter by integration ID")
    status: Optional[str] = Field(None, description="Filter by job status")
    job_type: Optional[str] = Field(None, description="Filter by job type")
    start_date: Optional[datetime] = Field(
        None, description="Filter jobs after this date"
    )
    end_date: Optional[datetime] = Field(
        None, description="Filter jobs before this date"
    )
    organization_id: Optional[int] = Field(
        None, description="Filter by organization ID"
    )
    search: Optional[str] = Field(None, description="Search in job name or description")

    @field_validator("search")
    @classmethod
    def validate_search(cls, v: Optional[str]) -> Optional[str]:
        if v and len(v) < 3:
            raise ValueError("Search term must be at least 3 characters")
        return v

    @field_validator("end_date")
    @classmethod
    def validate_date_range(cls, v: Optional[datetime], info: ValidationInfo) -> Optional[datetime]:
        values = info.data
        if v and "start_date" in values and values["start_date"]:
            if v < values["start_date"]:
                raise ValueError("End date must be after start date")
        return v


class GetIntegrationJobRunDTO(BaseModel):
    """DTO for retrieving a specific integration job run."""

    job_id: int = Field(..., description="Job run ID")
    include_logs: bool = Field(True, description="Include job execution logs")
    include_metrics: bool = Field(True, description="Include job metrics")
    include_steps: bool = Field(True, description="Include job execution steps")


class CreateIntegrationJobRunDTO(BaseModel):
    """DTO for creating a new integration job run."""

    integration_id: int = Field(..., description="Integration ID")
    job_type: str = Field(..., description="Job type")
    job_name: str = Field(..., description="Job name")
    description: Optional[str] = Field(None, description="Job description")
    config: Dict[str, Any] = Field(
        default_factory=dict, description="Job configuration"
    )
    parameters: Dict[str, Any] = Field(
        default_factory=dict, description="Job parameters"
    )
    priority: int = Field(1, ge=1, le=10, description="Job priority (1-10)")
    scheduled_at: Optional[datetime] = Field(
        None, description="Scheduled execution time"
    )
    timeout_minutes: Optional[int] = Field(
        None, ge=1, le=1440, description="Timeout in minutes"
    )
    retry_count: int = Field(0, ge=0, le=5, description="Number of retry attempts")
    organization_id: Optional[int] = Field(None, description="Organization ID")

    @field_validator("job_name")
    @classmethod
    def validate_job_name(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Job name cannot be empty")
        if len(v) > 200:
            raise ValueError("Job name too long (max 200 characters)")
        return v.strip()

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: Optional[str]) -> Optional[str]:
        if v and len(v) > 1000:
            raise ValueError("Description too long (max 1000 characters)")
        return v


class UpdateIntegrationJobRunDTO(BaseModel):
    """DTO for updating an integration job run."""

    job_name: Optional[str] = Field(None, description="Updated job name")
    description: Optional[str] = Field(None, description="Updated job description")
    config: Optional[Dict[str, Any]] = Field(
        None, description="Updated job configuration"
    )
    parameters: Optional[Dict[str, Any]] = Field(
        None, description="Updated job parameters"
    )
    priority: Optional[int] = Field(
        None, ge=1, le=10, description="Updated job priority"
    )
    scheduled_at: Optional[datetime] = Field(
        None, description="Updated scheduled execution time"
    )
    timeout_minutes: Optional[int] = Field(
        None, ge=1, le=1440, description="Updated timeout in minutes"
    )

    @field_validator("job_name")
    @classmethod
    def validate_job_name(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            if not v or not v.strip():
                raise ValueError("Job name cannot be empty")
            if len(v) > 200:
                raise ValueError("Job name too long (max 200 characters)")
            return v.strip()
        return v

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and len(v) > 1000:
            raise ValueError("Description too long (max 1000 characters)")
        return v


class CancelIntegrationJobRunDTO(BaseModel):
    """DTO for canceling an integration job run."""

    job_id: int = Field(..., description="Job run ID")
    reason: Optional[str] = Field(None, description="Reason for cancellation")
    force_cancel: bool = Field(False, description="Force cancel even if job is running")

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, v: Optional[str]) -> Optional[str]:
        if v and len(v) > 500:
            raise ValueError("Reason too long (max 500 characters)")
        return v


class RetryIntegrationJobRunDTO(BaseModel):
    """DTO for retrying an integration job run."""

    job_id: int = Field(..., description="Job run ID")
    retry_config: Optional[Dict[str, Any]] = Field(
        None, description="Override configuration for retry"
    )
    reset_parameters: bool = Field(False, description="Reset job parameters for retry")
