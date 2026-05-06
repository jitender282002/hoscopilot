# from __future__ import annotations

"""Dependency injection providers for Auth endpoints.

This module contains FastAPI dependency providers that wire up the application's
dependency injection container to the API endpoints.
"""

import logging
from typing import Any, Callable, TYPE_CHECKING

from dependency_injector.wiring import inject, Provide
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer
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
    use_case_name: str, container_attribute: str = "auth_container"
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


http_bearer = HTTPBearer(auto_error=False)

if TYPE_CHECKING:
    from app.core.di import Container
    from app.core.security.rsa_keys import RSAKeyManager
    from app.domain.auth.interfaces.token_service import ITokenService
    from app.domain.auth.interfaces.token_blacklist_service import (
        ITokenBlacklistService,
    )


def get_container(request: Request) -> "Container":
    """Get the dependency injection container from the request state."""
    # This dependency still needs Request because it extracts the container from app state
    # This is a constrained usage and justifiable, unlike passing Request to Use Cases.
    # However, for consistency we could inject ApplicationContainer directly where needed.
    return request.app.state.container


def get_rsa_key_manager(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> "RSAKeyManager":
    """Get RSA key manager from the application container."""
    return container.security_container.rsa_key_manager()


def get_token_service(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> "ITokenService":
    """Get token service from the application container."""
    return container.security_container.jwt_service()


def get_token_blacklist(
    container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
) -> "ITokenBlacklistService":
    """Get token blacklist service from the application container."""
    return container.security_container.token_blacklist_service()


async def get_current_user(
    current_user: User = Depends(require_authenticated),
    get_use_case=Depends(
        _provide_use_case(
            "get_admin_user_by_id", container_attribute="admin_users_container"
        )
    ),
) -> Any:
    """Get current user from JWT token with tracing.

    Args:
        current_user: The authenticated user from JWT
        get_use_case: The injected use case for retrieving user details

    Returns:
        The current user with full details
    """
    # Get request ID from context
    request_ctx = request_context_var.get()
    request_id = request_ctx.request_id if request_ctx else "unknown"

    with tracer.start_as_current_span("get_current_user_dependency") as span:
        span.set_attribute("http.request_id", request_id)
        span.set_attribute(
            "user.id", str(current_user.id) if current_user else "anonymous"
        )

        try:
            user = await get_use_case.execute(current_user.id)
            if not user:
                error_msg = f"User not found with ID: {current_user.id}"
                logger.warning(error_msg)
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED, detail=error_msg
                )
            return user
        except HTTPException:
            raise
        except Exception as e:
            error_msg = f"Error retrieving current user: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while retrieving the user",
            )


from app.domain.enums.user_type import UserType


async def get_current_admin_user(
    request: Request,
    get_use_case=Depends(
        _provide_use_case(
            "get_admin_user_by_id", container_attribute="admin_users_container"
        )
    ),
    _: str = Depends(http_bearer),  # Keep for Swagger UI integration
) -> Any:
    """Dependency to get the current authenticated admin user from Context."""

    # 1. Get user from Context (populated by AuthContextMiddleware)
    # Using request.state.current_user directly or via AuthContext helper
    current_user = getattr(request.state, "current_user", None)

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if not current_user:
        raise credentials_exception

    forbidden_exception = HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Insufficient permissions",
    )

    # 2. Validation
    if current_user.user_type != UserType.ADMIN.value:
        raise forbidden_exception

    # 3. Fetch full entity (Domain Logic)
    # We use the ID from the context user
    try:
        user = await get_use_case.execute(int(current_user.sub))

        if not user:
            raise credentials_exception

        return user

    except Exception:
        logger.exception(f"Error resolving admin user entity for ID {current_user.sub}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal authentication error",
        )


def get_current_active_user(
    current_user: str = Depends(get_current_user),
    # Add user repository dependency here when implemented
):
    """Dependency to get the current active user."""
    # TODO: Add user status check when user repository is implemented
    # if user.is_disabled:
    #     raise HTTPException(status_code=400, detail="Inactive user")
    return current_user
