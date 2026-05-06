"""Dependency injection providers for Organization endpoints.

This module contains FastAPI dependency providers that wire up the application's
dependency injection container to the API endpoints.
"""
import logging
from typing import Any, Callable

from dependency_injector.wiring import inject, Provide
from fastapi import Depends, HTTPException, status
from opentelemetry import trace

from app.bootstrap.application import ApplicationContainer
from app.core.auth import require_admin, require_superadmin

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
    use_case_name: str, container_attribute: str = "organizations_container"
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


# Common dependencies
async def get_active_organization(
    org_id: int,
    get_use_case=Depends(_provide_use_case("get_organization")),
) -> Any:
    """Get active organization by ID with proper error handling and tracing.

    Args:
        org_id: The ID of the organization to retrieve
        get_use_case: The injected use case for retrieving organizations

    Returns:
        The requested organization

    Raises:
        HTTPException: If the organization is not found or access is denied
    """
    # Get request ID from context
    request_ctx = request_context_var.get()
    request_id = request_ctx.request_id if request_ctx else "unknown"

    with tracer.start_as_current_span("get_active_organization_dependency") as span:
        span.set_attributes(
            {
                "organization.id": org_id,
                "http.request_id": request_id,
            }
        )

        try:
            organization = await get_use_case.execute(org_id)
            if not organization:
                error_msg = f"Organization not found with ID: {org_id}"
                logger.warning(error_msg)
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail=error_msg
                )

            if not organization.is_active():
                error_msg = f"Organization is not active with ID: {org_id}"
                logger.warning(error_msg)
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN, detail=error_msg
                )

            return organization

        except HTTPException:
            raise
        except Exception as e:
            error_msg = f"Error retrieving organization {org_id}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while retrieving the organization",
            )


async def get_current_organization(
    current_user=Depends(require_superadmin),
    get_use_case=Depends(_provide_use_case("get_organization")),
) -> Any:
    """Get current organization from JWT token with proper error handling and tracing.

    Args:
        current_user: The authenticated admin user
        get_use_case: The injected use case for retrieving organizations

    Returns:
        The requested organization

    Raises:
        HTTPException: If the organization is not found or access is denied
    """
    # Get request ID from context
    request_ctx = request_context_var.get()
    request_id = request_ctx.request_id if request_ctx else "unknown"

    with tracer.start_as_current_span("get_current_organization_dependency") as span:
        span.set_attributes(
            {
                "http.request_id": request_id,
                "user.id": str(current_user.id) if current_user else "anonymous",
            }
        )

        try:
            # Extract organization_id from JWT tenant_id claim (assuming it contains the org ID)
            tenant_id = getattr(current_user, "tenant_id", None)

            if tenant_id:
                org_id = int(tenant_id)
                return await get_use_case.execute(org_id)

            # Clear, client-facing error when no organization context is present
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Organization context is missing from access token. "
                    "This endpoint requires an organization-scoped token with a 'tenant_id' claim."
                ),
            )
        except HTTPException:
            raise
        except Exception as e:
            error_msg = f"Error retrieving current organization: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while retrieving the organization",
            )


# Export common dependencies for easier imports
__all__ = ["get_organization", "get_active_organization", "get_current_organization"]


# Additional dependency providers
async def get_create_org_actor(current_user=Depends(require_admin)):
    """Get current user for organization creation operations."""
    return current_user


# Create type-annotated dependency providers
get_organization_by_id_use_case = _provide_use_case("get_organization")
list_organizations_use_case = _provide_use_case("list_organizations")
create_organization_use_case = _provide_use_case("create_organization")
update_organization_use_case = _provide_use_case("update_organization")
delete_organization_use_case = _provide_use_case("delete_organization")
restore_organization_use_case = _provide_use_case("restore_organization")
search_organizations_use_case = _provide_use_case("search_organizations")
activate_organization_use_case = _provide_use_case("activate_organization")
deactivate_organization_use_case = _provide_use_case("deactivate_organization")


async def get_organization_for_admin(
    organization_id: int,
    current_user=Depends(require_superadmin),
    get_use_case=Depends(_provide_use_case("get_organization")),
) -> Any:
    """Get any organization by ID (admin only)."""
    org = await get_use_case.execute(organization_id)
    if not org:
        from fastapi import HTTPException, status

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )
    return org


from app.core.auth import require_permission
from app.core.permissions import Permission


async def get_organization_for_management(
    organization_id: int,
    current_user=Depends(require_permission(Permission.ADMIN_ORGANIZATION_MANAGEMENT)),
    get_use_case=Depends(_provide_use_case("get_organization")),
) -> Any:
    """Get organization for management (admin can access any, org user only their own)."""
    org = await get_use_case.execute(organization_id)
    if not org:
        from fastapi import HTTPException, status

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )

    # Check if org user is trying to access their own organization
    if hasattr(current_user, "tenant_id") and current_user.tenant_id:
        if str(current_user.tenant_id) != str(organization_id):
            from fastapi import HTTPException, status

            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: You can only manage your own organization",
            )

    return org
