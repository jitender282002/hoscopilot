from __future__ import annotations

from dependency_injector import containers, providers

from app.application.org_roles.use_cases.create_org_role import CreateOrgRoleUseCase
from app.application.org_roles.use_cases.delete_org_role import DeleteOrgRoleUseCase
from app.application.org_roles.use_cases.get_org_role_by_id import GetOrgRoleByIdUseCase
from app.application.org_roles.use_cases.list_org_roles import ListOrgRolesUseCase
from app.application.org_roles.use_cases.update_org_role import UpdateOrgRoleUseCase
from app.infrastructure.org_roles.repository_impl import OrgRoleRepositoryImpl


class OrgRolesContainer(containers.DeclarativeContainer):
    """Dependency injection container for Organization Roles module.

    This container provides all the necessary dependencies for the organization roles feature,
    including repositories, services, and use cases.
    """

    config = providers.Configuration()

    # Core services
    logger = providers.Callable(lambda: None)  # Will be injected from parent container
    permission_validator = (
        providers.Dependency()
    )  # PermissionValidator for advanced validation

    # Database dependencies
    unit_of_work = providers.Dependency()
    db_session_factory = providers.Dependency()

    # Session factory provider for repositories (following admin_users pattern)
    session_factory = providers.Callable(
        lambda db_factory: db_factory.session_factory,
        db_session_factory,
    )

    # Repository
    org_role_repository = providers.Singleton(
        OrgRoleRepositoryImpl,
        session_factory=session_factory,
        permission_validator=permission_validator,
    )

    # Use Cases
    list_org_roles_use_case = providers.Factory(
        ListOrgRolesUseCase,
        repository=org_role_repository,
        unit_of_work=unit_of_work,
        logger=logger,
    )
    get_org_role_use_case = providers.Factory(
        GetOrgRoleByIdUseCase,
        repository=org_role_repository,
        unit_of_work=unit_of_work,
        logger=logger,
    )
    create_org_role_use_case = providers.Factory(
        CreateOrgRoleUseCase,
        repository=org_role_repository,
        unit_of_work=unit_of_work,
        logger=logger,
    )
    update_org_role_use_case = providers.Factory(
        UpdateOrgRoleUseCase,
        repository=org_role_repository,
        unit_of_work=unit_of_work,
        logger=logger,
    )
    delete_org_role_use_case = providers.Factory(
        DeleteOrgRoleUseCase,
        repository=org_role_repository,
        unit_of_work=unit_of_work,
        logger=logger,
    )
