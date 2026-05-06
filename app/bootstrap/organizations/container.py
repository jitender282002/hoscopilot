"""Organizations module container.

This container provides all dependencies related to organization management,
including repositories, services, and use cases following Clean Architecture and DDD principles.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Protocol, TypeVar, runtime_checkable

from dependency_injector import providers

from app.application.organizations.use_cases.activate_organization import (
    ActivateOrganization,
)
from app.application.organizations.use_cases.create_organization import (
    CreateOrganizationUseCase,
)
from app.application.organizations.use_cases.deactivate_organization import (
    DeactivateOrganization,
)
from app.application.organizations.use_cases.delete_organization import (
    DeleteOrganization,
)
from app.application.organizations.use_cases.get_organization_by_id import (
    GetOrganizationById,
)
from app.application.organizations.use_cases.list_organizations import ListOrganizations
from app.application.organizations.use_cases.restore_organization import (
    RestoreOrganization,
)
from app.application.organizations.use_cases.search_organizations import (
    SearchOrganizations,
)
from app.application.organizations.use_cases.update_organization import (
    UpdateOrganization,
)
from app.bootstrap.base_container import BaseContainer
from app.domain.organizations.entities import Organization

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
class OrganizationRepository(Protocol):
    """Protocol for organization repository operations."""

    async def create(self, organization: Organization) -> Organization:
        ...

    async def get_by_id(self, org_id: str) -> Optional[Organization]:
        ...

    async def get_by_slug(self, slug: str) -> Optional[Organization]:
        ...

    async def update(self, organization: Organization) -> None:
        ...

    async def delete(self, org_id: str) -> None:
        ...

    async def list_organizations(self, filters: Dict[str, Any]) -> List[Organization]:
        ...


class OrganizationsContainer(BaseContainer):
    """Organizations feature container — inherits infrastructure from BaseContainer.

    This container provides all dependencies for organization management,
    including repositories, services, and use cases, following Clean Architecture
    and Domain-Driven Design principles.

    Dependencies are organized by their role in the application architecture:
    - Repositories: Data access layer
    - Use Cases: Application-specific operations
    """

    # ========================================================================
    # Module-Specific Dependencies (not in BaseContainer)
    # ========================================================================
    settings = providers.Dependency()
    """Application settings provider.

    Expected to provide:
    - MAX_ORGANIZATIONS_PER_USER: Maximum organizations a user can create
    - DEFAULT_ORGANIZATION_SETTINGS: Default settings for new organizations
    - ORGANIZATION_NAME_MAX_LENGTH: Maximum length for organization names
    - ORGANIZATION_SLUG_MAX_LENGTH: Maximum length for organization slugs
    """

    # audit_logger = BaseContainer.audit_logger
    """Audit logging service for security-relevant events.

    Implements the AuditLogger protocol with the following method:
    - log_event(event_type: str, user_id: str, details: dict[str, Any]) -> None
    """

    unit_of_work = BaseContainer.unit_of_work
    """Unit of Work for transaction management.

    Provides:
    - Transaction boundaries
    - Commit/rollback operations
    - Event collection for domain events
    """

    # ========================================================================
    # Repositories
    # ========================================================================
    organization_repository = providers.Factory(
        "app.infrastructure.organizations.repository_impl.OrganizationRepositoryImpl",
        unit_of_work=BaseContainer.unit_of_work,
    )
    """Organization repository.

    Handles:
    - CRUD operations for organizations
    - Organization lookup by ID or slug
    - Organization listing with filters
    """

    # ========================================================================
    # Use Cases
    # ========================================================================
    # Organization Management
    create_organization = providers.Factory(
        CreateOrganizationUseCase,
        repository=organization_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )

    get_organization = providers.Factory(
        GetOrganizationById,
        repository=organization_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
    )

    update_organization = providers.Factory(
        UpdateOrganization,
        repository=organization_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )

    delete_organization = providers.Factory(
        DeleteOrganization,
        repository=organization_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )

    activate_organization = providers.Factory(
        ActivateOrganization,
        repository=organization_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )

    deactivate_organization = providers.Factory(
        DeactivateOrganization,
        repository=organization_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )

    restore_organization = providers.Factory(
        RestoreOrganization,
        repository=organization_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )

    list_organizations = providers.Factory(
        ListOrganizations,
        repository=organization_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
    )

    search_organizations = providers.Factory(
        SearchOrganizations,
        repository=organization_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
    )
