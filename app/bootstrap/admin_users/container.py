"""Admin Users module container.

This container provides all dependencies related to admin user management,
including repositories, services, and use cases following Clean Architecture and DDD principles.
"""
from __future__ import annotations

from typing import Any, Dict, Protocol, TypeVar, runtime_checkable

from dependency_injector import providers

from app.bootstrap.base_container import BaseContainer
from app.domain.admin_users.interfaces import AdminUserRepository
from app.infrastructure.db.repositories.auth.password_reset_repository import (
    SQLAlchemyPasswordResetRepository,
)
from app.infrastructure.org_users.repository_impl import OrgUserRepositoryImpl
from app.domain.auth.services.password_service import (
    PasswordService as DomainPasswordService,
)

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
class PasswordService(Protocol):
    """Protocol defining the password service interface."""

    async def hash_password(self, password: str) -> str:
        ...

    async def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        ...

    async def validate_password_policy(self, password: str) -> Dict[str, bool]:
        ...


class AdminUsersContainer(BaseContainer):
    """Admin Users feature container — inherits infrastructure from BaseContainer.

    This container provides all dependencies for admin user management,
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
    settings = providers.Dependency(instance_of=object)
    """Application settings provider.

    Expected to provide:
    - JWT_SECRET_KEY: Secret key for JWT token generation
    - JWT_ACCESS_TOKEN_EXPIRE_SECONDS: Access token expiration time
    - JWT_REFRESH_TOKEN_EXPIRE_DAYS: Refresh token expiration time
    - PASSWORD_MIN_LENGTH: Minimum password length
    - PASSWORD_REQUIRE_UPPERCASE: Require uppercase letters
    - PASSWORD_REQUIRE_LOWERCASE: Require lowercase letters
    - PASSWORD_REQUIRE_DIGITS: Require digits
    - PASSWORD_REQUIRE_SPECIAL: Require special characters
    """

    admin_user_repository = providers.Dependency(instance_of=AdminUserRepository)
    """Admin user repository for data access operations.

    Implements the AdminUserRepository interface with methods for:
    - CRUD operations on admin users
    - User lookup by email/ID
    - User authentication and validation
    """

    unified_password_service = providers.Dependency(instance_of=PasswordService)
    """Unified password service for password hashing and validation.

    Provides:
    - Password hashing using Argon2
    - Password verification
    - Password strength validation
    """

    jwt_service = providers.Dependency(instance_of=object)
    """JWT service for token generation and validation.

    Provides:
    - Access token generation
    - Refresh token generation
    - Token validation and decoding
    """

    hybrid_auth_service = providers.Dependency(instance_of=object)
    """Hybrid authentication service for multi-factor authentication.

    Provides:
    - Multi-factor authentication support
    - Authentication method coordination
    """

    # ========================================================================
    # Repositories (provided by ApplicationContainer)
    # ========================================================================
    # admin_user_repository is wired from ApplicationContainer as Dependency

    org_user_repository = providers.Factory(
        OrgUserRepositoryImpl,
        unit_of_work=BaseContainer.unit_of_work,
        password_service=unified_password_service,
        jwt_service=jwt_service,
    )
    """Organization user repository.

    Handles all database operations for organization users.
    """

    password_reset_repository = providers.Factory(
        SQLAlchemyPasswordResetRepository,
        unit_of_work=BaseContainer.unit_of_work,
    )
    """Password reset repository.

    Handles password reset token storage and validation.
    """

    domain_password_service = providers.Factory(
        DomainPasswordService,
        repository=password_reset_repository,
        password_registry=unified_password_service,
        token_expiry_minutes=settings.provided.EMAIL_RESET_TOKEN_EXPIRE_MINUTES,
    )
    """Domain password service for reset tokens and high-level operations."""

    # ========================================================================
    # Use Cases
    # ========================================================================
    # User Management
    create_admin_user = providers.Factory(
        "app.application.admin_users.use_cases.create_admin_user.CreateAdminUserUseCase",
        repository=admin_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        password_service=unified_password_service,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Create a new admin user.

    Dependencies:
    - repository: Admin user repository
    - unit_of_work: Database transaction management
    - password_service: For password hashing and validation
    - logger: Application logger
    """

    get_admin_user_by_id = providers.Factory(
        "app.application.admin_users.use_cases.get_user_by_id.GetAdminByIdUseCase",
        repository=admin_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
    )
    """Retrieve an admin user by ID."""

    list_admin_users = providers.Factory(
        "app.application.admin_users.use_cases.list_users.ListAdminsUseCase",
        repository=admin_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
        tracer=BaseContainer.tracer,
        security_logger=BaseContainer.security_logger,
    )
    """List all admin users with optional filtering."""

    search_admin_users = providers.Factory(
        "app.application.admin_users.use_cases.search_users.SearchUsers",
        repository=admin_user_repository,
    )
    """Search admin users with various criteria."""

    update_admin_user = providers.Factory(
        "app.application.admin_users.use_cases.update_user_profile.UpdateAdminUseCase",
        repository=admin_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
        security_logger=BaseContainer.security_logger,
    )
    """Update an admin user's profile information."""

    # Authentication & Authorization
    login_admin_user = providers.Factory(
        "app.application.admin_users.use_cases.login.LoginAdminUseCase",
        repository=admin_user_repository,
        jwt_service=jwt_service,
        unit_of_work=BaseContainer.unit_of_work,
        settings=settings,
        password_service=unified_password_service,
        hybrid_auth_service=hybrid_auth_service,
    )
    """Handle admin user login with credentials."""

    change_admin_password = providers.Factory(
        "app.application.admin_users.use_cases.change_user_password.ChangePasswordUseCase",
        repository=admin_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        password_service=unified_password_service,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Change an admin user's password."""

    request_password_reset = providers.Factory(
        "app.application.admin_users.use_cases.request_password_reset.RequestPasswordResetUseCase",
        repository=admin_user_repository,
        password_service=domain_password_service,
        password_hasher=unified_password_service,
        email_service=BaseContainer.email_service,
        unit_of_work=BaseContainer.unit_of_work,
        settings=settings,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Initiate the password reset process for an admin user."""

    reset_admin_password = providers.Factory(
        "app.application.admin_users.use_cases.reset_password.ResetPasswordUseCase",
        repository=admin_user_repository,
        password_service=domain_password_service,
        unit_of_work=BaseContainer.unit_of_work,
        settings=settings,
        audit_logger=BaseContainer.audit_logger,
        logger=BaseContainer.logger,
    )
    """Complete the password reset process using a valid token."""

    generate_password_reset_link = providers.Factory(
        "app.application.admin_users.use_cases.generate_password_reset_link.GeneratePasswordResetLink",
        admin_user_repository=admin_user_repository,
        password_reset_repository=password_reset_repository,
        email_service=BaseContainer.email_service,
        unit_of_work=BaseContainer.unit_of_work,
        password_service=domain_password_service,
        password_hasher=unified_password_service,
        settings=settings,
    )
    """Generate a password reset link for an admin user."""

    send_org_user_password_reset = providers.Factory(
        "app.application.admin_users.use_cases.send_org_user_password_reset.SendOrgUserPasswordResetUseCase",
        org_user_repository=org_user_repository,
        password_service=domain_password_service,
        password_hasher=unified_password_service,
        email_service=BaseContainer.email_service,
        unit_of_work=BaseContainer.unit_of_work,
        settings=settings,
        logger=BaseContainer.logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Send password reset invitation to an org user (super admin only)."""

    # User Lifecycle Management
    activate_admin_user = providers.Factory(
        "app.application.admin_users.use_cases.activate_user.ActivateUser",
        repository=admin_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        tracer=BaseContainer.tracer,
        security_logger=BaseContainer.security_logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Activate a deactivated admin user account."""

    deactivate_admin_user = providers.Factory(
        "app.application.admin_users.use_cases.deactivate_user.DeactivateAdminUserUseCase",
        repository=admin_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        tracer=BaseContainer.tracer,
        security_logger=BaseContainer.security_logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Deactivate an admin user account."""

    soft_delete_admin_user = providers.Factory(
        "app.application.admin_users.use_cases.soft_delete_user.DeleteAdminUseCase",
        repository=admin_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        tracer=BaseContainer.tracer,
        security_logger=BaseContainer.security_logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Soft delete an admin user (marks as deleted but retains data)."""

    restore_admin_user = providers.Factory(
        "app.application.admin_users.use_cases.restore_user.RestoreAdminUserUseCase",
        repository=admin_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        tracer=BaseContainer.tracer,
        security_logger=BaseContainer.security_logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Restore a soft-deleted admin user."""

    permanently_delete_admin_user = providers.Factory(
        "app.application.admin_users.use_cases.permanently_delete_user.PermanentlyDeleteUser",
        repository=admin_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        tracer=BaseContainer.tracer,
        security_logger=BaseContainer.security_logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Permanently delete an admin user and all associated data."""

    # Security & Auditing
    revoke_all_sessions = providers.Factory(
        "app.application.admin_users.use_cases.revoke_all_sessions.RevokeAllSessions",
        repository=admin_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        tracer=BaseContainer.tracer,
        security_logger=BaseContainer.security_logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Revoke all active sessions for an admin user."""

    get_user_audit_logs = providers.Factory(
        "app.application.admin_users.use_cases.audit_log_for_user.AuditLogForUser",
        repository=admin_user_repository,
        logger=BaseContainer.logger,
    )
    """Retrieve audit logs for a specific admin user."""

    view_user_activity = providers.Factory(
        "app.application.admin_users.use_cases.view_user_activity_log.ViewUserActivityLog",
        repository=admin_user_repository,
        logger=BaseContainer.logger,
    )
    """View detailed activity logs for an admin user."""

    # Bulk Operations
    bulk_create_admin_users = providers.Factory(
        "app.application.admin_users.use_cases.bulk_create_users.BulkCreateUsers",
        repository=admin_user_repository,
        password_service=unified_password_service,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
    )
    """Create multiple admin users in a single operation."""

    change_user_role = providers.Factory(
        "app.application.admin_users.use_cases.change_user_role.ChangeRoleUseCase",
        repository=admin_user_repository,
        unit_of_work=BaseContainer.unit_of_work,
        logger=BaseContainer.logger,
        tracer=BaseContainer.tracer,
        security_logger=BaseContainer.security_logger,
        audit_logger=BaseContainer.audit_logger,
    )
    """Change the role of an admin user."""
