"""DTOs for EHR Sync Job module."""

from .request import (
    CreateEHRSyncJobDTO,
    UpdateEHRSyncJobDTO,
    GetEHRSyncJobDTO,
    ListEHRSyncJobsDTO,
    DeleteEHRSyncJobDTO,
    StartEHRSyncJobDTO,
    StopEHRSyncJobDTO,
    PauseEHRSyncJobDTO,
    ResumeEHRSyncJobDTO,
    RetryEHRSyncJobDTO,
)

from .response import (
    EHRSyncJobResponseDTO,
    EHRSyncJobListResponseDTO,
    CreateEHRSyncJobResponseDTO,
    UpdateEHRSyncJobResponseDTO,
    DeleteEHRSyncJobResponseDTO,
    StartEHRSyncJobResponseDTO,
    StopEHRSyncJobResponseDTO,
    PauseEHRSyncJobResponseDTO,
    ResumeEHRSyncJobResponseDTO,
    RetryEHRSyncJobResponseDTO,
    EHRSyncJobStatsResponseDTO,
)

__all__ = [
    # Request DTOs
    "CreateEHRSyncJobDTO",
    "UpdateEHRSyncJobDTO",
    "GetEHRSyncJobDTO",
    "ListEHRSyncJobsDTO",
    "DeleteEHRSyncJobDTO",
    "StartEHRSyncJobDTO",
    "StopEHRSyncJobDTO",
    "PauseEHRSyncJobDTO",
    "ResumeEHRSyncJobDTO",
    "RetryEHRSyncJobDTO",
    # Response DTOs
    "EHRSyncJobResponseDTO",
    "EHRSyncJobListResponseDTO",
    "CreateEHRSyncJobResponseDTO",
    "UpdateEHRSyncJobResponseDTO",
    "DeleteEHRSyncJobResponseDTO",
    "StartEHRSyncJobResponseDTO",
    "StopEHRSyncJobResponseDTO",
    "PauseEHRSyncJobResponseDTO",
    "ResumeEHRSyncJobResponseDTO",
    "RetryEHRSyncJobResponseDTO",
    "EHRSyncJobStatsResponseDTO",
]
