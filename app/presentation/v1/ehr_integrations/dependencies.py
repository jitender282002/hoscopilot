"""Dependency injection providers for EHR Integrations endpoints.

This module contains FastAPI dependency providers that wire up the application's
dependency injection container to the API endpoints.
"""
import logging
from typing import Any, Callable

from dependency_injector.wiring import inject, Provide
from fastapi import Depends, HTTPException, status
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
    logger.debug(f"Dependency used: {dependency_name} (total: {_dependency_usage[dependency_name]})")

def get_dependency_usage() -> dict:
    """Get usage statistics for all dependencies."""
    return dict(_dependency_usage)

from app.core.middleware.request_context import request_context_var

def _provide_use_case(use_case_name: str) -> Callable:
    """Create a dependency provider for a specific use case with tracing and monitoring.

    Args:
        use_case_name: The name of the use case to provide.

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
                # Get the use case factory from the container
                use_case_factory = getattr(container.ehr_integrations, use_case_name, None)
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
async def get_ehr_integration(
    integration_id: str,
    current_user: User = Depends(require_authenticated),
    get_use_case=Depends(_provide_use_case("get_ehr_integration_use_case")),
) -> Any:
    """Get EHR integration by ID with proper error handling and tracing.

    Args:
        integration_id: The ID of the EHR integration to retrieve
        current_user: The authenticated user
        get_use_case: The injected use case for retrieving EHR integrations

    Returns:
        The requested EHR integration

    Raises:
        HTTPException: If the integration is not found or access is denied
    """
    # Get request ID from context
    request_ctx = request_context_var.get()
    request_id = request_ctx.request_id if request_ctx else "unknown"

    with tracer.start_as_current_span("get_ehr_integration_dependency") as span:
        span.set_attributes({
            "ehr_integration.id": integration_id,
            "http.request_id": request_id,
            "user.id": str(current_user.id) if current_user else "anonymous"
        })

        try:
            integration = await get_use_case.execute(integration_id)
            if not integration:
                error_msg = f"EHR integration not found with ID: {integration_id}"
                logger.warning(error_msg)
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=error_msg
                )

            return integration

        except HTTPException:
            raise
        except Exception as e:
            error_msg = f"Error retrieving EHR integration {integration_id}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while retrieving the EHR integration"
            )

# Export common dependencies for easier imports
__all__ = [
    "get_ehr_integration"
]
