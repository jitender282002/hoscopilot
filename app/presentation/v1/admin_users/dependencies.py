"""Dependency injection providers for admin users endpoints.

This module contains FastAPI dependency providers that wire up the application's
dependency injection container to the API endpoints.
"""
import logging
from typing import Any, Callable

from dependency_injector.wiring import inject, Provide
from fastapi import Depends, HTTPException, status
from opentelemetry import trace

from app.bootstrap.application import ApplicationContainer
from app.core.auth import require_admin_auto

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
    use_case_name: str, container_attribute: str = "admin_users_container"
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

        # Get request ID from context if available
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


async def get_current_admin_user(
    current_user=Depends(require_admin_auto),
    get_use_case=Depends(_provide_use_case("get_admin_user_by_id")),
) -> Any:
    """Get current admin user from JWT token with tracing."""

    # Get request ID from context
    request_ctx = request_context_var.get()
    request_id = request_ctx.request_id if request_ctx else "unknown"

    with tracer.start_as_current_span("get_current_admin_user_dependency") as span:
        span.set_attribute("http.request_id", request_id)

        try:
            # Extract user_id from JWT subclaim (assuming it contains the user ID)
            user_id = int(current_user.sub)
            span.set_attribute("user.id", user_id)

            user = await get_use_case.execute(user_id)
            if not user:
                error_msg = f"Admin user not found with ID: {user_id}"
                logger.warning(error_msg)
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED, detail=error_msg
                )
            return user
        except HTTPException:
            raise
        except Exception as e:
            error_msg = f"Error retrieving current admin user: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while retrieving the admin user",
            )


# Create type-annotated dependency providers
# Create type-annotated dependency providers
create_admin_user_use_case = _provide_use_case("create_admin_user")
update_admin_user_use_case = _provide_use_case("update_admin_user")
list_admin_users_use_case = _provide_use_case("list_admin_users")
delete_admin_user_use_case = _provide_use_case("soft_delete_admin_user")
change_password_use_case = _provide_use_case("change_admin_password")
change_role_use_case = _provide_use_case("change_user_role")
activate_user_use_case = _provide_use_case("activate_admin_user")
deactivate_user_use_case = _provide_use_case("deactivate_admin_user")
permanent_delete_user_use_case = _provide_use_case("permanently_delete_admin_user")
restore_user_use_case = _provide_use_case("restore_admin_user")
bulk_create_users_use_case = _provide_use_case("bulk_create_admin_users")
revoke_sessions_use_case = _provide_use_case("revoke_all_sessions")
generate_reset_link_use_case = _provide_use_case("generate_password_reset_link")
send_org_user_password_reset_use_case = _provide_use_case("send_org_user_password_reset")
get_admin_by_id_use_case = _provide_use_case("get_admin_user_by_id")
login_use_case = _provide_use_case("login_admin_user")
view_activity_log_use_case = _provide_use_case("view_user_activity")

# Password reset use cases (used by auth router)
request_password_reset_use_case = _provide_use_case("request_password_reset")
reset_password_use_case = _provide_use_case("reset_admin_password")

# Role management use cases
get_org_user_role_use_case = _provide_use_case(
    "get_user_role_use_case", container_attribute="org_users_container"
)
set_org_user_role_use_case = _provide_use_case(
    "set_user_role_use_case", container_attribute="org_users_container"
)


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
