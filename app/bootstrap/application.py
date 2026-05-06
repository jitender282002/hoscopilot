import logging

from dependency_injector import providers
from opentelemetry import trace

# Feature container imports
from app.bootstrap.admin_users.container import AdminUsersContainer
from app.bootstrap.ai_agent_logs.container import AIAgentLogsContainer
from app.bootstrap.audit_logs.container import AuditLogsContainer
from app.bootstrap.audit_security.container import AuditSecurityContainer
from app.bootstrap.auth.container import AuthContainer
from app.bootstrap.base_container import BaseContainer
from app.bootstrap.dashboard_cache.container import DashboardCacheContainer
from app.bootstrap.ehr_integration.container import EHRIntegrationContainer
from app.bootstrap.escalation_rules.container import EscalationRulesContainer
from app.bootstrap.export_history.container import ExportHistoryContainer
from app.bootstrap.integration_job_runs.container import IntegrationJobRunsContainer
from app.bootstrap.notification_events.container import NotificationEventsContainer
from app.bootstrap.notification_rules.container import NotificationRulesContainer
from app.bootstrap.notifications.container import NotificationsContainer

from app.bootstrap.org_users.container import OrgUsersContainer
from app.bootstrap.organizations.container import OrganizationsContainer
from app.bootstrap.permissions_catalog.container import PermissionsCatalogContainer
from app.bootstrap.security.container import SecurityContainer
from app.bootstrap.security_logs.container import SecurityLogsContainer
from app.bootstrap.system.container import SystemContainer
from app.bootstrap.system_settings.container import SystemSettingsContainer
from app.core.config import Settings
from app.infrastructure.db import UnitOfWork

# Infrastructure imports
from app.infrastructure.db.factory import DBSessionFactory
from app.infrastructure.services.security_logger_adapter import SecurityLoggerAdapter
from app.infrastructure.services.simple_audit_logger import SimpleAuditLogger

logger = logging.getLogger(__name__)




class ApplicationContainer(BaseContainer):
    """Main application container — orchestrates infra + features.

    Inherits from BaseContainer:
    - config, logger
    - db_session_factory, unit_of_work, session_factory
    - redis_client (Singleton)
    - permission_validator (Singleton)

    Adds:
    - Concrete config implementation (Settings)
    - Database factory/UoW wiring
    - All 20 feature containers
    - Application initialization lifecycle
    """

    # ------------------------------------------------------------------
    # Configuration (override BaseContainer.config)
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # Core Services (override BaseContainer deps)
    # ------------------------------------------------------------------
    # ------------------------------------------------------------------
    # Settings Object (Concrete Pydantic Model)
    # ------------------------------------------------------------------
    settings_obj = providers.Singleton(Settings)

    # ------------------------------------------------------------------
    # Core Services (override BaseContainer deps)
    # ------------------------------------------------------------------
    logger = providers.Singleton(
        logging.getLogger,
        "app",
    )

    security_logger = providers.Singleton(
        SecurityLoggerAdapter,
        logger=logger,
    )

    tracer = providers.Object(trace.get_tracer("app"))

    # ------------------------------------------------------------------
    # Data Access
    # ------------------------------------------------------------------
    db_session_factory = providers.Singleton(
        DBSessionFactory,
        settings=settings_obj,
    )

    redis_client = providers.Singleton(
        BaseContainer.create_redis_client,
        config=settings_obj,
    )

    # ------------------------------------------------------------------
    # Email service (shared across features)
    # ------------------------------------------------------------------
    from app.infrastructure.email.email_factory import create_email_service

    email_service = providers.Singleton(
        create_email_service,
        settings=settings_obj,
    )

    # ------------------------------------------------------------------
    # Feature containers - Audit Logs (defined early for logger dependency)
    # ------------------------------------------------------------------
    
    # Audit Logs needs a UnitOfWork, but CANNOT use the main 'unit_of_work' 
    # because that depends on 'event_publisher' which depends on 'audit_logger' 
    # which depends on 'audit_logs_container'.
    # We create a specific UoW for audit logs that does NOT publish events (avoids cycle).
    audit_unit_of_work = providers.Factory(
        UnitOfWork,
        session_factory=db_session_factory.provided.session_factory,
        event_publisher=None, # explicit break of cycle
    )

    # Audit Logs Container needs base services but NOT audit_logger (circular dep avoided)
    audit_logs_container = providers.Container(
        AuditLogsContainer,
        db_session_factory=db_session_factory,
        settings=settings_obj,
        logger=logger,
        # audit_logger not passed, as it is not used by AuditLogsContainer internally
        security_logger=security_logger,
        tracer=tracer,
        email_service=email_service,
        unit_of_work=audit_unit_of_work, # Use independent UoW
    )

    # ------------------------------------------------------------------
    # Audit Logger (Core Service depending on Audit Feature)
    # ------------------------------------------------------------------
    from app.infrastructure.services.database_audit_logger import DatabaseAuditLogger
    
    audit_logger = providers.Singleton(
        DatabaseAuditLogger,
        create_audit_log=audit_logs_container.create_audit_log,
        logger=logger,
    )

    # ------------------------------------------------------------------
    # Event Bus & Main UnitOfWork
    # ------------------------------------------------------------------
    # Event Publisher (needs to be created before UoW)
    from app.infrastructure.events.event_publisher import EventPublisher
    from app.infrastructure.events.config import EventPublisherConfig

    # Event Publisher Configuration
    event_publisher_config = providers.Singleton(
        EventPublisherConfig.from_settings,
        settings=settings_obj,
    )

    security_logs_repository = providers.Singleton(
        "app.infrastructure.security_logs.repository_impl.SecurityLogsRepositoryImpl",
        session_factory=db_session_factory.provided.session_factory,
    )

    event_publisher = providers.Singleton(
        EventPublisher,
        audit_logger=audit_logger,
        security_logs_repository=security_logs_repository,
        config=event_publisher_config,
    )

    unit_of_work = providers.Factory(
        UnitOfWork,
        session_factory=db_session_factory.provided.session_factory,
        event_publisher=event_publisher,
    )

    # ------------------------------------------------------------------
    # Security container (provides JWT, password services, etc.)
    # ------------------------------------------------------------------
    security_container = providers.Container(
        SecurityContainer,
        db_session_factory=db_session_factory,
        settings=settings_obj,
        logger=logger,
        audit_logger=audit_logger,
        security_logger=security_logger,
        tracer=tracer,
        redis_client=redis_client,
    )

    # ------------------------------------------------------------------
    # Repository providers (shared across containers)
    # ------------------------------------------------------------------
    # AI Agent Logs
    ai_agent_logs_repository = providers.Factory(
        "app.infrastructure.ai_agent_logs.repository_impl.AIAgentLogsRepositoryImpl",
        unit_of_work=unit_of_work,
    )

    # Audit Security
    audit_security_repository = providers.Factory(
        "app.infrastructure.audit.security.repository_impl.AuditSecurityRepositoryImpl",
        unit_of_work=unit_of_work,
    )

    # Dashboard Cache (uses session_factory, not unit_of_work)
    dashboard_cache_repository = providers.Factory(
        "app.infrastructure.dashboard_cache.repository_impl.DashboardCacheRepositoryImpl",
        unit_of_work=unit_of_work,
    )

    # EHR Integration (uses unit_of_work)
    ehr_integration_repository = providers.Factory(
        "app.infrastructure.ehr_integrations.repository_impl.EHRIntegrationRepositoryImpl",
        unit_of_work=unit_of_work,
    )

    # Escalation Rules
    escalation_rules_repository = providers.Factory(
        "app.infrastructure.escalation_rules.repository_impl.EscalationRulesRepositoryImpl",
        unit_of_work=unit_of_work,
    )

    # Export History
    export_task_repository = providers.Factory(
        "app.infrastructure.export_history.repository_impl.ExportTaskRepositoryImpl",
        unit_of_work=unit_of_work,
    )

    # Admin Users
    admin_user_repository = providers.Factory(
        "app.infrastructure.admin_users.repository_impl.AdminUserRepositoryImpl",
        unit_of_work=unit_of_work,
        password_service=security_container.unified_password_service,
        jwt_service=security_container.jwt_service,
    )

    org_user_repository = providers.Factory(
        "app.infrastructure.org_users.repository_impl.OrgUserRepositoryImpl",
        unit_of_work=unit_of_work,
        password_service=security_container.unified_password_service,
        jwt_service=security_container.jwt_service,
    )

    organization_repository = providers.Factory(
        "app.infrastructure.organizations.repository_impl.OrganizationRepositoryImpl",
        unit_of_work=unit_of_work,
    )

    invitation_repository = providers.Factory(
        "app.infrastructure.invitations.repository_impl.InvitationRepositoryImpl",
        unit_of_work=unit_of_work,
    )

    password_reset_repository = providers.Factory(
        "app.infrastructure.db.repositories.auth.password_reset_repository.SQLAlchemyPasswordResetRepository",
        unit_of_work=unit_of_work,
    )

    contact_repository = providers.Factory(
        "app.infrastructure.system.repository_impl.SQLAlchemyContactRepository",
        unit_of_work=unit_of_work,
    )

    # ------------------------------------------------------------------
    # Feature containers (all inherit ApplicationContainer → BaseContainer)
    # ------------------------------------------------------------------
    # Shared dependencies used across most feature containers
    _shared_dependencies = {
        "db_session_factory": db_session_factory,
        "settings": settings_obj,
        "logger": logger,
        "audit_logger": audit_logger,
        "security_logger": security_logger,
        "tracer": tracer,
        "email_service": email_service,
        "unit_of_work": unit_of_work,
    }

    system_container = providers.Container(
        SystemContainer,
        **_shared_dependencies,
    )
    admin_users_container = providers.Container(
        AdminUsersContainer,
        **_shared_dependencies,
        admin_user_repository=admin_user_repository,
        jwt_service=security_container.jwt_service,
        unified_password_service=security_container.unified_password_service,
        hybrid_auth_service=security_container.hybrid_auth_service,
    )
    org_users_container = providers.Container(
        OrgUsersContainer,
        **_shared_dependencies,
        hybrid_auth_service=security_container.hybrid_auth_service,
        org_user_repository=org_user_repository,
        organization_repository=organization_repository,
        invitation_repository=invitation_repository,
        password_reset_repository=password_reset_repository,
        unified_password_service=security_container.unified_password_service,
        jwt_service=security_container.jwt_service,
    )
    organizations_container = providers.Container(
        OrganizationsContainer,
        **_shared_dependencies,
    )
    ai_agent_logs_container = providers.Container(
        AIAgentLogsContainer,
        **_shared_dependencies,
        ai_agent_logs_repository=ai_agent_logs_repository,
    )
    
    # Audit Logs Container is defined above (line 89 approx)
    # audit_logs_container = providers.Container(
    #     AuditLogsContainer,
    #     **_shared_dependencies,
    # )
    
    audit_security_container = providers.Container(
        AuditSecurityContainer,
        **_shared_dependencies,
        audit_security_repository=audit_security_repository,
    )
    auth_container = providers.Container(
        AuthContainer,
        # Auth container has slightly different dependencies, handled explicitly or via shared dict intersection if needed
        # But it accepts shared deps too.
        **_shared_dependencies,
    )
    dashboard_cache_container = providers.Container(
        DashboardCacheContainer,
        **_shared_dependencies,
        dashboard_cache_repository=dashboard_cache_repository,
    )
    ehr_integration_container = providers.Container(
        EHRIntegrationContainer,
        **_shared_dependencies,
        ehr_integration_repository=ehr_integration_repository,
    )
    escalation_rules_container = providers.Container(
        EscalationRulesContainer,
        **_shared_dependencies,
        escalation_rules_repository=escalation_rules_repository,
        escalation_condition_repository=escalation_rules_repository,
    )
    export_history_container = providers.Container(
        ExportHistoryContainer,
        **_shared_dependencies,
        export_task_repository=export_task_repository,
    )
    integration_job_runs_container = providers.Container(
        IntegrationJobRunsContainer,
        **_shared_dependencies,
    )
    notification_events_container = providers.Container(
        NotificationEventsContainer,
        **_shared_dependencies,
    )
    notification_rules_container = providers.Container(
        NotificationRulesContainer,
        **_shared_dependencies,
    )
    notifications_container = providers.Container(
        NotificationsContainer,
        **_shared_dependencies,
    )

    permissions_catalog_container = providers.Container(
        PermissionsCatalogContainer,
        **_shared_dependencies,
    )
    security_logs_container = providers.Container(
        SecurityLogsContainer,
        **_shared_dependencies,
    )
    system_settings_container = providers.Container(
        SystemSettingsContainer,
        **_shared_dependencies,
    )

    # --- Cache Services (shared across features) ---
    cache_service = providers.Singleton(
        "app.infrastructure.cache.redis_cache_service.RedisCacheService",
        redis_client=redis_client,
    )

    dashboard_cache_service = providers.Singleton(
        "app.infrastructure.cache.dashboard_cache_service.DashboardCacheService",
        redis_client=redis_client,
    )

    query_cache_service = providers.Singleton(
        "app.infrastructure.cache.query_cache_service.QueryCacheService",
        redis_client=redis_client,
    )

    cache_invalidation_service = providers.Singleton(
        "app.infrastructure.cache.cache_invalidation_service.CacheInvalidationService",
        redis_client=redis_client,
    )

    # ------------------------------------------------------------------
    # Application Initialization
    # ------------------------------------------------------------------
    @staticmethod
    def _initialize_application(permission_validator, logger) -> None:
        """Initialize application services at startup.

        Args:
            permission_validator: Permission validator service
            logger: Application logger instance
        """
        from app.core.permissions import set_permission_validator

        set_permission_validator(validator=permission_validator)
        logger.info("✓ Application initialized")

    app_init = providers.Resource(
        _initialize_application,
        permission_validator=BaseContainer.permission_validator,
        logger=logger,
    )


def bootstrap_application_container() -> ApplicationContainer:
    """Bootstrap ApplicationContainer with full DI wiring.

    Initializes:
    - Configuration (Settings)
    - Database and session factory
    - Redis client
    - Permission validator
    - All 20 feature containers
    - Shared services (password, email, notifications)

    Usage:
        >>> container = bootstrap_application_container()
        >>> container.init_resources()  # Initialize app_init Resource
        >>> dashboard = container.system_container.dashboard_controller()
        >>> health = await dashboard.health()

    Returns:
        Fully wired ApplicationContainer ready for use.

    Raises:
        Exception: If critical services fail to initialize (config, db, redis)
    """
    container = ApplicationContainer()

    # Register shared services (password_hasher, email_service, notification_service)
    # The services are statically wired in the container definition above.

    return container
