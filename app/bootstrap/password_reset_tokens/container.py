from __future__ import annotations

from dependency_injector import containers, providers

from app.core.security import PasswordRegistry, JWKSRegistry, JWTManager
from app.domain.admin_users.services.email_service import EmailService
from app.infrastructure.db import UnitOfWork
from app.infrastructure.db.factory import DBSessionFactory
from app.infrastructure.password_reset_tokens.repository_impl import (
    PasswordResetTokenRepository,
)


class PasswordResetTokensContainer(containers.DeclarativeContainer):
    """Dependency injection container for Password Reset Tokens module.

    This container provides all the necessary dependencies for the password reset tokens feature,
    including repositories, services, and use cases.
    """

    # Configuration
    config = providers.Configuration()

    # Dependencies
    logger = providers.Dependency()

    password_service: providers.Provider[PasswordRegistry] = providers.Dependency(
        instance_of=PasswordRegistry
    )
    jwks_service: providers.Provider[JWKSRegistry] = providers.Dependency(
        instance_of=JWKSRegistry
    )
    jwt_service: providers.Provider[JWTManager] = providers.Dependency(
        instance_of=JWTManager
    )
    unit_of_work: providers.Provider[UnitOfWork] = providers.Dependency(
        instance_of=UnitOfWork
    )
    db_session_factory: providers.Provider[DBSessionFactory] = providers.Dependency(
        instance_of=DBSessionFactory
    )
    email_service: providers.Provider[EmailService] = providers.Dependency(
        instance_of=EmailService
    )

    # Session factory provider for repositories (following admin_users pattern)
    session_factory = providers.Callable(
        lambda db_factory: db_factory.session_factory,
        db_session_factory,
    )

    # Repositories
    password_reset_token_repository = providers.Singleton(
        PasswordResetTokenRepository,
        session_factory=session_factory,
    )

    # Placeholder for future use cases
    # When use cases are implemented, add them here:
    # create_password_reset_token_use_case = providers.Factory(
    #     CreatePasswordResetTokenUseCase,
    #     repository=password_reset_token_repository,
    #     logger=logger
    # )
