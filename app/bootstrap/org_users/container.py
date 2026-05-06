"""Organization Users module container.

This container provides all dependencies related to organization user management,
including repositories, services, and use cases following Clean Architecture and DDD principles.
"""
from __future__ import annotations

from typing import Any, Dict, Optional, Protocol, TypeVar, runtime_checkable

from dependency_injector import providers
from redis.asyncio import Redis as AsyncRedis

from app.application.org_users.use_cases.accept_invitation import (
    AcceptInvitationUseCase,
)
from app.application.org_users.use_cases.activate_org_user import ActivateOrgUserUseCase
from app.application.org_users.use_cases.change_password import ChangePasswordUseCase
from app.application.org_users.use_cases.create_invitation import (
    CreateInvitationUseCase,
)
from app.application.org_users.use_cases.create_org_user import CreateOrgUser
from app.application.org_users.use_cases.deactivate_org_user import (
    DeactivateOrgUserUseCase,
)
from app.application.org_users.use_cases.delete_org_user import DeleteOrgUserUseCase
from app.application.org_users.use_cases.get_org_user_by_id import GetOrgUserById
from app.application.org_users.use_cases.get_user_role import GetUserRoleUseCase
from app.application.org_users.use_cases.list_invitations import ListInvitationsUseCase
from app.application.org_users.use_cases.list_org_users import ListOrgUsers
from app.application.org_users.use_cases.login_org_user import LoginOrgUserUseCase
from app.application.org_users.use_cases.reinvite_user import ReinviteUserUseCase
from app.application.org_users.use_cases.request_password_reset import (
    RequestPasswordResetUseCase,
)
from app.application.org_users.use_cases.reset_password import ResetPasswordUseCase
from app.application.org_users.use_cases.restore_org_user import RestoreOrgUserUseCase
from app.application.org_users.use_cases.set_user_role import SetUserRoleUseCase
from app.application.org_users.use_cases.update_org_user import UpdateOrgUserUseCase
from app.application.org_users.use_cases.verify_invitation import (
    VerifyInvitationUseCase,
)
from app.bootstrap.base_container import BaseContainer
from app.core.security.hybrid_auth import HybridAuthService
from app.domain.auth.services.password_service import PasswordService as DomainPasswordService
from app.domain.org_users.services.invitation_service import InvitationService
from app.infrastructure.db.repositories.auth.password_reset_repository import (
    SQLAlchemyPasswordResetRepository,
)
from app.infrastructure.invitations.repository_impl import InvitationRepositoryImpl
from app.infrastructure.org_users.repository_impl import OrgUserRepositoryImpl
from app.infrastructure.organizations.repository_impl import OrganizationRepositoryImpl

# Type aliases for better type checking and readability
T = TypeVar("T")
RedisClient = AsyncRedis


@runtime_checkable
class AuditLogger(Protocol):
    """Protocol defining the audit logger interface."""

    async def log_event(
        self, event_type: str, user_id: str, details: Dict[str, Any]
    ) -> None:
        ...


@runtime_checkable
class PasswordService(Protocol):
    """Protocol defining the password service interface."""

    async def hash_password(self, password: str) -> str:
        ...

    async def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        ...

    async def validate_password_policy(self, password: str) -> Dict[str, bool]:
        ...


@runtime_checkable
class OrgUserRepository(Protocol):
    """Protocol for Org User repository operations."""

    async def create(self, user: Any) -> Any:
        ...

    async def get_by_id(self, user_id: str) -> Optional[Any]:
        ...

    async def get_by_email(self, email: str) -> Optional[Any]:
        ...

    async def update(self, user: Any) -> Any:
        ...

    async def delete(self, user_id: str) -> Any:
        ...

    async def list_users(self, *args: Any, **kwargs: Any) -> Any:
        ...


@runtime_checkable
class InvitationRepository(Protocol):
    """Protocol for Invitation repository operations."""

    async def create(self, invitation: Any) -> Any:
        ...

    async def get_by_token(self, token: str) -> Optional[Any]:
        ...

    async def get_by_email(self, email: str) -> Optional[Any]:
        ...

    async def update(self, invitation: Any) -> Any:
        ...

    async def delete(self, invitation_id: str) -> Any:
        ...


class OrgUsersContainer(BaseContainer):
    """Organization Users feature container — inherits infrastructure from BaseContainer.

    This container provides all dependencies for organization user management,
    including repositories, services, and use cases, following Clean Architecture
    and Domain-Driven Design principles.

    Dependencies are organized by their role in the application architecture:
    - Repositories: Data access layer
    - Services: Domain services
    - Use Cases: Application-specific operations

    All database operations use the unit of work pattern for transaction management.
    """

    # ========================================================================
    # Module-Specific Dependencies (not in BaseContainer)
    # ========================================================================
    settings = providers.Dependency(instance_of=object)
    """Application settings provider.

    Required settings:
    - JWT_SECRET_KEY: Secret key for JWT token signing
    - PASSWORD_HASH_ALGORITHM: Algorithm for password hashing
    - PASSWORD_HASH_ITERATIONS: Number of iterations for password hashing
    - INVITATION_EXPIRY_HOURS: Expiration time for user invitations
    - PASSWORD_RESET_EXPIRY_MINUTES: Expiration time for password reset tokens
    """

    hybrid_auth_service = providers.Dependency(instance_of=HybridAuthService)
    """Hybrid authentication service.

    Handles both JWT and session-based authentication.
    """

    # audit_logger is inherited from BaseContainer
    """Audit logging service for security-relevant events.

    Implements the AuditLogger protocol with the following method:
    - log_event(event_type: str, user_id: str, details: dict[str, Any]) -> None
    """

    unified_password_service = providers.Dependency(instance_of=PasswordService)
    """Unified password service for password operations.

    Implements the PasswordService protocol with the following methods:
    - hash_password(password: str) -> str
    - verify_password(plain_password: str, hashed_password: str) -> bool
    - validate_password_policy(password: str) -> dict[str, bool]
    """

    jwt_service = providers.Dependency(instance_of=object)
    """JWT service for token generation and validation.

    Handles JWT token creation, validation, and refresh operations.
    """



    # ========================================================================
    # Repositories
    # ========================================================================
    # All repositories use the unit_of_work from BaseContainer
    # to ensure proper transaction management.
    org_user_repository = providers.Factory(
        OrgUserRepositoryImpl,
        unit_of_work=BaseContainer.unit_of_work,
        password_service=unified_password_service,
        jwt_service=jwt_service,
    )
    """Organization User repository.

    Provides data access operations for organization users.
    """

    organization_repository = providers.Factory(
        OrganizationRepositoryImpl,
        unit_of_work=BaseContainer.unit_of_work,
    )
    """Organization repository.

    Provides data access operations for organizations.
    """

    invitation_repository = providers.Factory(
        InvitationRepositoryImpl,
        unit_of_work=BaseContainer.unit_of_work,
    )
    """Invitation repository.

    Manages user invitation data and operations.
    """

    password_reset_repository = providers.Factory(
        SQLAlchemyPasswordResetRepository,
        unit_of_work=BaseContainer.unit_of_work,
    )
    """Password reset repository.

    Handles password reset token storage and validation.
    """

    # ========================================================================
    # Services
    # ========================================================================
    invitation_service = providers.Factory(
        InvitationService,
    )
    """Invitation service.

    Handles the business logic for user invitations, including:
    - Creating and sending invitations
    - Validating invitation tokens
    - Processing invitation acceptance
    """

    domain_password_service = providers.Factory(
        DomainPasswordService,
        repository=password_reset_repository,
        password_registry=unified_password_service,
        token_expiry_minutes=settings.provided.EMAIL_RESET_TOKEN_EXPIRE_MINUTES,
    )
    """Domain password service for token management."""

    # ========================================================================
    # Use Cases - Organized by Functional Domain
    # ========================================================================

    create_org_user = providers.Factory(
        CreateOrgUser,
        repository=org_user_repository,
        organization_repository=organization_repository,
        unit_of_work=BaseContainer.unit_of_work,
        password_service=unified_password_service,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Create a new organization user.

    Handles user creation with proper validation, password hashing,
    and organization association.
    """

    get_org_user_by_id_use_case = providers.Factory(
        GetOrgUserById,
        repository=org_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
    )
    """Retrieve an organization user by ID.

    Performs authorization checks and audit logging.
    """

    list_org_users_use_case = providers.Factory(
        ListOrgUsers,
        repository=org_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
    )
    """List organization users with filtering and pagination.

    Supports filtering by organization, role, and status.
    """

    update_org_user_use_case = providers.Factory(
        UpdateOrgUserUseCase,
        repository=org_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        password_service=unified_password_service,  # Use unified_password_service instead of BaseContainer.password_service
        audit_logger=BaseContainer.audit_logger,
    )
    """Update an existing organization user.

    Handles user updates with proper validation and audit logging.
    """

    # --- Role Management ---
    set_user_role_use_case = providers.Factory(
        SetUserRoleUseCase,
        repository=org_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Set user role.

    Updates the role of a user.
    """

    get_user_role_use_case = providers.Factory(
        GetUserRoleUseCase,
        repository=org_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
    )
    """Get user role.

    Retrieves the role of a user.
    """

    # --- Lifecycle Management ---
    activate_org_user_use_case = providers.Factory(
        ActivateOrgUserUseCase,
        repository=org_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Activate a deactivated organization user.

    Restores user access and logs the activation event.
    """

    deactivate_org_user_use_case = providers.Factory(
        DeactivateOrgUserUseCase,
        repository=org_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Deactivate an active organization user.

    Revokes user access and logs the deactivation event.
    """

    delete_org_user_use_case = providers.Factory(
        DeleteOrgUserUseCase,
        repository=org_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Soft delete an organization user.

    Marks the user as deleted while preserving data integrity.
    """

    restore_org_user_use_case = providers.Factory(
        RestoreOrgUserUseCase,
        repository=org_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Restore a soft-deleted organization user.

    Recovers a previously deleted user account.
    """

    # --- Authentication ---
    login_use_case = providers.Factory(
        LoginOrgUserUseCase,
        repository=org_user_repository,
        jwt_service=jwt_service,
        password_service=unified_password_service,  # Use unified_password_service instead of BaseContainer.password_service
        unit_of_work=BaseContainer.unit_of_work,
        settings=settings,
        hybrid_auth_service=hybrid_auth_service,
        audit_logger=BaseContainer.audit_logger,
        logger=BaseContainer.logger,
    )
    """Authenticate an organization user.

    Validates credentials and issues authentication tokens.
    Supports both JWT and session-based authentication.
    """

    # --- Password Management ---
    change_password_use_case = providers.Factory(
        ChangePasswordUseCase,
        repository=org_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        password_service=unified_password_service,  # Use unified_password_service instead of BaseContainer.password_service
        email_service=BaseContainer.email_service,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Change a user's password.

    Validates the current password and updates to the new password.
    Sends a notification email on successful password change.
    """

    request_password_reset_use_case = providers.Factory(
        RequestPasswordResetUseCase,
        repository=org_user_repository,
        password_service=domain_password_service,
        password_hasher=unified_password_service,
        email_service=BaseContainer.email_service,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Initiate password reset process.

    Generates a secure reset token and sends a reset email to the user.
    """

    reset_password_use_case = providers.Factory(
        ResetPasswordUseCase,
        repository=org_user_repository,
        password_service=domain_password_service,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Complete password reset process.

    Validates the reset token and updates the user's password.
    """

    # --- Invitation Management ---
    create_invitation_use_case = providers.Factory(
        CreateInvitationUseCase,
        invitation_repository=invitation_repository,
        org_user_repository=org_user_repository,
        invitation_service=invitation_service,
        email_service=BaseContainer.email_service,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        settings=settings,
        audit_logger=BaseContainer.audit_logger,
    )
    """Create a new user invitation.

    Generates an invitation token and sends an invitation email.
    Validates organization membership and permissions.
    """

    verify_invitation_use_case = providers.Factory(
        VerifyInvitationUseCase,
        invitation_repository=invitation_repository,
        invitation_service=invitation_service,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        settings=settings,
    )
    """Verify an invitation token.

    Checks if an invitation is valid and has not expired.
    """

    accept_invitation_use_case = providers.Factory(
        AcceptInvitationUseCase,
        invitation_repository=invitation_repository,
        org_user_repository=org_user_repository,
        invitation_service=invitation_service,
        password_service=unified_password_service,  # Use unified_password_service instead of BaseContainer.password_service
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Accept an invitation and create a new user.

    Validates the invitation and creates a new user account.
    Handles organization assignment and sends a welcome email.
    """

    reinvite_user_use_case = providers.Factory(
        ReinviteUserUseCase,
        repository=invitation_repository,
        org_user_repository=org_user_repository,
        invitation_service=invitation_service,
        email_service=BaseContainer.email_service,
        unit_of_work=BaseContainer.unit_of_work,
        audit_logger=BaseContainer.audit_logger,
        logger=BaseContainer.logger,
    )
    """Resend an invitation email.

    Regenerates the invitation token and resends the invitation email.
    """

    list_invitations_use_case = providers.Factory(
        ListInvitationsUseCase,
        repository=invitation_repository,
        invitation_service=invitation_service,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
    )
    """List invitations with filtering and pagination.

    Supports filtering by organization, status, and expiration.
    """
