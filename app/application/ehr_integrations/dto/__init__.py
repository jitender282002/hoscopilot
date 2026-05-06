"""DTOs for EHR Integration module."""

from .request import (
    CreateEHRIntegrationDTO,
    UpdateEHRIntegrationDTO,
    GetEHRIntegrationDTO,
    ListEHRIntegrationsDTO,
    DeleteEHRIntegrationDTO,
    TestEHRIntegrationDTO,
    SyncEHRIntegrationDTO,
    ConfigureEHRIntegrationDTO,
)

from .response import (
    EHRIntegrationResponseDTO,
    EHRIntegrationListResponseDTO,
    CreateEHRIntegrationResponseDTO,
    UpdateEHRIntegrationResponseDTO,
    DeleteEHRIntegrationResponseDTO,
    TestEHRIntegrationResponseDTO,
    SyncEHRIntegrationResponseDTO,
    ConfigureEHRIntegrationResponseDTO,
    EHRIntegrationStatsResponseDTO,
)

__all__ = [
    # Request DTOs
    "CreateEHRIntegrationDTO",
    "UpdateEHRIntegrationDTO",
    "GetEHRIntegrationDTO",
    "ListEHRIntegrationsDTO",
    "DeleteEHRIntegrationDTO",
    "TestEHRIntegrationDTO",
    "SyncEHRIntegrationDTO",
    "ConfigureEHRIntegrationDTO",
    # Response DTOs
    "EHRIntegrationResponseDTO",
    "EHRIntegrationListResponseDTO",
    "CreateEHRIntegrationResponseDTO",
    "UpdateEHRIntegrationResponseDTO",
    "DeleteEHRIntegrationResponseDTO",
    "TestEHRIntegrationResponseDTO",
    "SyncEHRIntegrationResponseDTO",
    "ConfigureEHRIntegrationResponseDTO",
    "EHRIntegrationStatsResponseDTO",
]
