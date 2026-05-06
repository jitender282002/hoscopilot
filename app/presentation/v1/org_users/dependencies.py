"""Dependency injection providers for Organization Users endpoints.

This module contains FastAPI dependency providers that wire up the application's
dependency injection container to the API endpoints.
"""
import logging
from typing import Any, Callable

from dependency_injector.wiring import inject, Provide
from fastapi import Depends
from opentelemetry import trace

from app.bootstrap.application import ApplicationContainer
from app.core.auth import require_authenticated
from app.domain.admin_users.entities import AdminUser as User

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)

# Track usage of dependencies
_dependency_usage = {}


def _track_dependency_usage(dependency_name: str) -> None:
    """Track usage of a dependency for monitoring and debugging."""
    _dependency_usage[dependency_name] = _dependency_usage.get(dependency_name, 0) + 1
    logger.debug(
        f"Dependency used: {dependency_name} (total: {_dependency_usage[dependency_name]})"
    )


def get_dependency_usage() -> dict:
    """Get usage statistics for all dependencies."""
    return dict(_dependency_usage)


from app.core.middleware.request_context import request_context_var


def _provide_use_case(
    use_case_name: str, container_attribute: str = "org_users_container"
) -> Callable:
    """Create a dependency provider for a specific use case with tracing and monitoring.

    Args:
        use_case_name: The name of the use case to provide.
        container_attribute: The name of the container attribute to look in.

    Returns:
        A dependency provider function that can be used with FastAPI's Depends().
    """

    @inject
    async def provider(
        container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
    ) -> Any:
        # Track dependency usage
        _track_dependency_usage(use_case_name)

        # Get request ID from context
        request_ctx = request_context_var.get()
        request_id = request_ctx.request_id if request_ctx else "unknown"

        # Create a span for this dependency
        with tracer.start_as_current_span(f"dependency.{use_case_name}") as span:
            span.set_attribute("http.request_id", request_id)
            span.set_attribute("dependency.name", use_case_name)

            try:
                # Get the container instance
                container_instance = getattr(container, container_attribute, None)
                if container_instance is None:
                    error_msg = f"Container attribute not found: {container_attribute}"
                    raise ValueError(error_msg)

                # Get the use case factory from the container
                use_case_factory = getattr(container_instance, use_case_name, None)
                if use_case_factory is None:
                    error_msg = f"No such use case: {use_case_name}"
                    logger.error(error_msg)
                    span.record_exception(ValueError(error_msg))
                    span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
                    raise ValueError(error_msg)

                # Call the factory to create a new instance
                instance = use_case_factory()
                span.set_status(trace.Status(trace.StatusCode.OK))
                return instance

            except Exception as e:
                logger.exception(f"Error providing use case {use_case_name}")
                span.record_exception(e)
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                raise

    # Set the name and docstring for better debugging
    provider.__name__ = f"{use_case_name}_provider"
    provider.__doc__ = f"Dependency provider for {use_case_name} use case."
    return provider


async def get_current_active_org_user(
    current_user: User = Depends(require_authenticated),
    get_use_case=Depends(_provide_use_case("get_org_user_by_id_use_case")),
) -> Any:
    """Get current active org user from JWT token."""
    # For admin users accessing org endpoints, we need to handle differently
    if current_user.user_type != "org_user":
        # Admin user - return basic info with a default organization
        return {
            "id": current_user.sub,
            "organization_id": getattr(
                current_user, "organization_id", 1
            ),  # Default org
            "email": getattr(current_user, "email", None),
            "name": getattr(current_user, "name", None),
            "role": current_user.role.value,
        }

    # Org user - fetch from database
    user_id = int(current_user.sub)
    return await get_use_case.execute(user_id)


# Use case dependencies using the provider pattern
create_org_user_use_case = _provide_use_case("create_org_user")
login_use_case = _provide_use_case("login_use_case")
get_org_user_by_id_use_case = _provide_use_case("get_org_user_by_id_use_case")
list_org_users_use_case = _provide_use_case("list_org_users_use_case")
update_org_user_use_case = _provide_use_case("update_org_user_use_case")
delete_org_user_use_case = _provide_use_case("delete_org_user_use_case")
restore_org_user_use_case = _provide_use_case("restore_org_user_use_case")
activate_org_user_use_case = _provide_use_case("activate_org_user_use_case")
deactivate_org_user_use_case = _provide_use_case("deactivate_org_user_use_case")
request_password_reset_use_case = _provide_use_case("request_password_reset_use_case")
reset_password_use_case = _provide_use_case("reset_password_use_case")
change_password_use_case = _provide_use_case("change_password_use_case")
create_invitation_use_case = _provide_use_case("create_invitation_use_case")
verify_invitation_use_case = _provide_use_case("verify_invitation_use_case")
accept_invitation_use_case = _provide_use_case("accept_invitation_use_case")
reinvite_user_use_case = _provide_use_case("reinvite_user_use_case")
list_invitations_use_case = _provide_use_case("list_invitations_use_case")
set_user_role_use_case = _provide_use_case("set_user_role_use_case")


@inject
async def get_settings_dependency(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> Any:
    """Provide Settings instance from DI container."""
    return container.settings_obj()


@inject
async def get_hybrid_auth_service(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> Any:
    """Provide HybridAuthService instance from DI container."""
    return container.security_container.hybrid_auth_service()
