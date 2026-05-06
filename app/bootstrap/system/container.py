from typing import Any, Dict, Protocol, TypeVar, runtime_checkable

from dependency_injector import providers

from app.application.system.controllers.dashboard_controller import DashboardController
from app.application.system.services.integrations_service import IntegrationsService
from app.application.system.services.system_health_service import SystemHealthService
from app.application.system.services.user_activity_service import UserActivityService
from app.bootstrap.base_container import BaseContainer
from app.core.tasks.metrics_updater import MetricsUpdater
from app.infrastructure.metrics.system_metrics import SystemMetricsClient
from app.infrastructure.realtime.redis_pubsub import RedisPubSub

# Type aliases for better type checking and readability
T = TypeVar("T")


@runtime_checkable
class SystemMetrics(Protocol):
    """Protocol for System Metrics."""

    async def get_metrics(self) -> Dict[str, Any]:
        ...


class SystemContainer(BaseContainer):
    """System feature container — inherits infrastructure from BaseContainer.

    This container provides all dependencies for system management,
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
    """Application settings provider."""

    # ========================================================================
    # Infrastructure / Clients
    # ========================================================================
    metrics_client = providers.Factory(SystemMetricsClient, cache_ttl=5)

    realtime_pubsub = providers.Factory(
        RedisPubSub,
        redis_client=BaseContainer.redis_client,
    )

    # ========================================================================
    # Application Services
    # ========================================================================
    system_health_service = providers.Factory(
        SystemHealthService,
        metrics_client=metrics_client,
    )

    user_activity_service = providers.Factory(
        UserActivityService,
        user_repository=providers.Callable(lambda: None),  # Placeholder for now
    )

    integrations_service = providers.Factory(
        IntegrationsService,
        session_factory=BaseContainer.session_factory,
    )

    # ========================================================================
    # Controller / API facade
    # ========================================================================
    dashboard_controller = providers.Factory(
        DashboardController,
        health_service=system_health_service,
        user_activity_service=user_activity_service,
        integration_service=integrations_service,
        cache_ttl=30,
    )

    # ========================================================================
    # Background Tasks
    # ========================================================================
    metrics_updater = providers.Factory(
        MetricsUpdater, dashboard_controller=dashboard_controller, update_interval=5
    )
