from __future__ import annotations

from dependency_injector import containers, providers

from app.application.org_memberships.use_cases import (
    ListOrgMembershipsUseCase,
    CreateOrgMembershipUseCase,
    GetOrgMembershipUseCase,
    ChangeMembershipRoleUseCase,
)
from app.infrastructure.org_memberships.repository_impl import OrgMembershipRepositoryImpl


class OrgMembershipsContainer(containers.DeclarativeContainer):
    """Dependency injection container for Organization Memberships module.

    This container provides all the necessary dependencies for the organization memberships feature,
    including repositories, services, and use cases.
    """

    config = providers.Configuration()

    # Core services
    logger = providers.Callable(lambda: None)  # Will be injected from parent container

    # Database dependencies
    unit_of_work = providers.Dependency()
    db_session_factory = providers.Dependency()

    # Session factory provider for repositories (following admin_users pattern)
    session_factory = providers.Callable(
        lambda db_factory: db_factory.session_factory,
        db_session_factory,
    )

    # Repository implementations
    org_membership_repository = providers.Factory(
        OrgMembershipRepositoryImpl,
        session_factory=session_factory,
    )

    # Use cases
    list_org_memberships_use_case = providers.Factory(
        ListOrgMembershipsUseCase,
        repository=org_membership_repository,
    )

    create_org_membership_use_case = providers.Factory(
        CreateOrgMembershipUseCase,
        repository=org_membership_repository,
    )

    get_org_membership_use_case = providers.Factory(
        GetOrgMembershipUseCase,
        repository=org_membership_repository,
    )

    change_membership_role_use_case = providers.Factory(
        ChangeMembershipRoleUseCase,
        repository=org_membership_repository,
    )
