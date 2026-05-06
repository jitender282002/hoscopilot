"""EHR Integration module container.

This container provides all dependencies related to EHR integrations,
including repositories, services, and use cases following Clean Architecture
and Domain-Driven Design principles.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Protocol, TypeVar, runtime_checkable

from dependency_injector import providers

from app.bootstrap.base_container import BaseContainer
from app.domain.ehr_integrations.entities import EHRIntegration, EHRDataMapping

# Type aliases for better type checking and readability
T = TypeVar("T")


@runtime_checkable
class AuditLogger(Protocol):
    """Protocol defining the audit logger interface."""

    async def log_event(
        self, event_type: str, user_id: str, details: Dict[str, Any]
    ) -> None:
        ...


@runtime_checkable
class EHRIntegrationRepository(Protocol):
    """Protocol for EHR Integration repository operations."""

    async def create(self, integration: EHRIntegration) -> EHRIntegration:
        ...

    async def get_by_id(self, integration_id: str) -> Optional[EHRIntegration]:
        ...

    async def get_by_system(self, system_name: str) -> Optional[EHRIntegration]:
        ...

    async def update(self, integration: EHRIntegration) -> None:
        ...

    async def delete(self, integration_id: str) -> None:
        ...

    async def list_integrations(self, filters: Dict[str, Any]) -> List[EHRIntegration]:
        ...

    async def test_connection(self, integration_id: str) -> bool:
        ...


@runtime_checkable
class EHRDataMappingRepository(Protocol):
    """Protocol for EHR Data Mapping repository operations."""

    async def create_mapping(self, mapping: EHRDataMapping) -> EHRDataMapping:
        ...

    async def get_mapping_by_id(self, mapping_id: str) -> Optional[EHRDataMapping]:
        ...

    async def get_mappings_by_integration(
        self, integration_id: str
    ) -> List[EHRDataMapping]:
        ...

    async def update_mapping(self, mapping: EHRDataMapping) -> None:
        ...

    async def delete_mapping(self, mapping_id: str) -> None:
        ...


@runtime_checkable
class EHRIntegrationService(Protocol):
    """Protocol for EHR Integration service operations."""

    async def create_integration(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def get_integration(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def update_integration(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def delete_integration(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def test_connection(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def create_mapping(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def get_mappings(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def update_mapping(self, *args: Any, **kwargs: Any) -> Any:
        ...

    async def delete_mapping(self, *args: Any, **kwargs: Any) -> Any:
        ...


class EHRIntegrationContainer(BaseContainer):
    """EHR Integration feature container — inherits infrastructure from BaseContainer.

    This container provides all dependencies for EHR integrations,
    including repositories, services, and use cases, following Clean Architecture
    and Domain-Driven Design principles.

    Dependencies are organized by their role in the application architecture:
    - Repositories: Data access layer
    - Services: Domain services
    - Use Cases: Application-specific operations
    """

    # ========================================================================
    # Module-Specific Dependencies (not in BaseContainer)
    # ========================================================================
    settings = providers.Dependency()
    """Application settings provider.
    
    Expected to provide:
    - EHR_INTEGRATION_TIMEOUT: Timeout for EHR API calls
    - EHR_INTEGRATION_RETRY_ATTEMPTS: Number of retry attempts
    - EHR_INTEGRATION_BATCH_SIZE: Batch size for data synchronization
    - EHR_INTEGRATION_SYNC_INTERVAL: Interval for automatic synchronization
    """

    # audit_logger = BaseContainer.audit_logger
    """Audit logging service for security-relevant events.
    
    Implements the AuditLogger protocol with the following method:
    - log_event(event_type: str, user_id: str, details: dict[str, Any]) -> None
    """

    # ========================================================================
    # Repositories
    # ========================================================================
    ehr_integration_repository = providers.Dependency(
        instance_of=EHRIntegrationRepository
    )
    """EHR Integration repository.
    
    Handles:
    - CRUD operations for EHR integrations
    - Integration configuration management
    - Connection testing
    """

    ehr_data_mapping_repository = providers.Dependency(
        instance_of=EHRDataMappingRepository
    )
    """EHR Data Mapping repository.
    
    Handles:
    - Data field mapping between systems
    - Mapping configuration management
    - Mapping validation
    """

    # ========================================================================
    # Use Cases
    # ========================================================================
    # Integration Management
    create_ehr_integration = providers.Factory(
        "app.application.ehr_integrations.use_cases.create_integration.CreateEHRIntegrationUseCase",
        ehr_integration_repository=ehr_integration_repository,
        unit_of_work=BaseContainer.unit_of_work,
        settings=settings,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Create a new EHR integration.
    
    Dependencies:
    - ehr_integration_repository: For integration storage
    - unit_of_work: For transaction management
    - settings: For timeout configuration
    - logger: For application logging
    - audit_logger: For security auditing
    """

    get_ehr_integration = providers.Factory(
        "app.application.ehr_integrations.use_cases.get_integration.GetEHRIntegrationUseCase",
        ehr_integration_repository=ehr_integration_repository,
        logger=BaseContainer.logger,
    )
    """Retrieve an EHR integration by ID or system name.
    
    Dependencies:
    - ehr_integration_repository: For integration retrieval
    - logger: For application logging
    """

    update_ehr_integration = providers.Factory(
        "app.application.ehr_integrations.use_cases.update_integration.UpdateEHRIntegrationUseCase",
        ehr_integration_repository=ehr_integration_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Update an EHR integration configuration.
    
    Dependencies:
    - ehr_integration_repository: For integration updates
    - unit_of_work: For transaction management
    - logger: For application logging
    - audit_logger: For security auditing
    """

    delete_ehr_integration = providers.Factory(
        "app.application.ehr_integrations.use_cases.delete_integration.DeleteEHRIntegrationUseCase",
        ehr_integration_repository=ehr_integration_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Delete an EHR integration.
    
    Dependencies:
    - ehr_integration_repository: For integration deletion
    - unit_of_work: For transaction management
    - logger: For application logging
    - audit_logger: For security auditing
    """

    # Connection Management
    test_ehr_integration_connection = providers.Factory(
        "app.application.ehr_integrations.use_cases.test_connection.TestEHRIntegrationConnectionUseCase",
        ehr_integration_repository=ehr_integration_repository,
        settings=settings,
        logger=BaseContainer.logger,
    )
    """Test connection to an EHR system.
    
    Dependencies:
    - ehr_integration_repository: For connection testing
    - settings: For timeout configuration
    - logger: For application logging
    """

    # Data Mapping Management
    create_ehr_data_mapping = providers.Factory(
        "app.application.ehr_integrations.use_cases.create_mapping.CreateEHRDataMappingUseCase",
        ehr_data_mapping_repository=ehr_data_mapping_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Create a new EHR data mapping.
    
    Dependencies:
    - ehr_data_mapping_repository: For mapping storage
    - unit_of_work: For transaction management
    - logger: For application logging
    - audit_logger: For security auditing
    """

    get_ehr_data_mappings = providers.Factory(
        "app.application.ehr_integrations.use_cases.get_mappings.GetEHRDataMappingsUseCase",
        ehr_data_mapping_repository=ehr_data_mapping_repository,
        logger=BaseContainer.logger,
    )
    """Get EHR data mappings for an integration.
    
    Dependencies:
    - ehr_data_mapping_repository: For mapping retrieval
    - logger: For application logging
    """

    update_ehr_data_mapping = providers.Factory(
        "app.application.ehr_integrations.use_cases.update_mapping.UpdateEHRDataMappingUseCase",
        ehr_data_mapping_repository=ehr_data_mapping_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Update an EHR data mapping.
    
    Dependencies:
    - ehr_data_mapping_repository: For mapping updates
    - unit_of_work: For transaction management
    - logger: For application logging
    - audit_logger: For security auditing
    """

    delete_ehr_data_mapping = providers.Factory(
        "app.application.ehr_integrations.use_cases.delete_mapping.DeleteEHRDataMappingUseCase",
        ehr_data_mapping_repository=ehr_data_mapping_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Delete an EHR data mapping.
    
    Dependencies:
    - ehr_data_mapping_repository: For mapping deletion
    - unit_of_work: For transaction management
    - logger: For application logging
    - audit_logger: For security auditing
    """

    # ========================================================================
    # Service Layer
    # ========================================================================
    ehr_integration_service = providers.Factory(
        "app.application.ehr_integrations.services.EHRIntegrationService",
        create_integration=create_ehr_integration,
        get_integration=get_ehr_integration,
        update_integration=update_ehr_integration,
        delete_integration=delete_ehr_integration,
        test_connection=test_ehr_integration_connection,
        create_mapping=create_ehr_data_mapping,
        get_mappings=get_ehr_data_mappings,
        update_mapping=update_ehr_data_mapping,
        delete_mapping=delete_ehr_data_mapping,
        logger=BaseContainer.logger,
    )
    """EHR Integration service providing a unified interface for integration operations."""

    # ========================================================================
    # Compatibility Aliases
    # ========================================================================
    # For backward compatibility
    repository = ehr_integration_repository
    service = ehr_integration_service
