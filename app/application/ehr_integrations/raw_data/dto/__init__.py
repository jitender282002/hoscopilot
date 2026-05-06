"""DTOs for EHR Raw Data module."""

from .request import (
    CreateEHRRawDataDTO,
    GetEHRRawDataDTO,
    ListEHRRawDataDTO,
    DeleteEHRRawDataDTO,
    ProcessEHRRawDataDTO,
    ValidateEHRRawDataDTO,
    ExportEHRRawDataDTO,
    ArchiveEHRRawDataDTO,
)

from .response import (
    EHRRawDataResponseDTO,
    EHRRawDataListResponseDTO,
    CreateEHRRawDataResponseDTO,
    DeleteEHRRawDataResponseDTO,
    ProcessEHRRawDataResponseDTO,
    ValidateEHRRawDataResponseDTO,
    ExportEHRRawDataResponseDTO,
    ArchiveEHRRawDataResponseDTO,
    EHRRawDataStatsResponseDTO,
)

__all__ = [
    # Request DTOs
    "CreateEHRRawDataDTO",
    "GetEHRRawDataDTO",
    "ListEHRRawDataDTO",
    "DeleteEHRRawDataDTO",
    "ProcessEHRRawDataDTO",
    "ValidateEHRRawDataDTO",
    "ExportEHRRawDataDTO",
    "ArchiveEHRRawDataDTO",
    # Response DTOs
    "EHRRawDataResponseDTO",
    "EHRRawDataListResponseDTO",
    "CreateEHRRawDataResponseDTO",
    "DeleteEHRRawDataResponseDTO",
    "ProcessEHRRawDataResponseDTO",
    "ValidateEHRRawDataResponseDTO",
    "ExportEHRRawDataResponseDTO",
    "ArchiveEHRRawDataResponseDTO",
    "EHRRawDataStatsResponseDTO",
]
