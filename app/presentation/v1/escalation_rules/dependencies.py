"""Dependency injection providers for Escalation Rules endpoints.

This module contains FastAPI dependency providers that wire up the application's
dependency injection container to the API endpoints.
"""
import logging
from typing import Any, Callable

from dependency_injector.wiring import inject, Provide
from fastapi import Depends
from opentelemetry import trace

from app.bootstrap.application import ApplicationContainer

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
                use_case_factory = getattr(container.escalation_rules, use_case_name, None)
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

# Log usage statistics
list_escalation_rules_use_case = _provide_use_case("list_escalation_rules_use_case")
create_escalation_rule_use_case = _provide_use_case("create_escalation_rule_use_case")
get_escalation_rule_use_case = _provide_use_case("get_escalation_rule_use_case")
update_escalation_rule_use_case = _provide_use_case("update_escalation_rule_use_case")
delete_escalation_rule_use_case = _provide_use_case("delete_escalation_rule_use_case")
evaluate_escalation_rule_use_case = _provide_use_case("evaluate_escalation_rule_use_case")
test_escalation_rule_use_case = _provide_use_case("test_escalation_rule_use_case")

# Condition use cases
create_condition_use_case = _provide_use_case("create_condition_use_case")
get_conditions_use_case = _provide_use_case("get_conditions_use_case")
update_condition_use_case = _provide_use_case("update_condition_use_case")
delete_condition_use_case = _provide_use_case("delete_condition_use_case")
trigger_escalation_use_case = _provide_use_case("trigger_escalation_use_case")

__all__ = [
    "list_escalation_rules_use_case",
    "create_escalation_rule_use_case",
    "get_escalation_rule_use_case",
    "update_escalation_rule_use_case",
    "delete_escalation_rule_use_case",
    "evaluate_escalation_rule_use_case",
    "test_escalation_rule_use_case",
    "create_condition_use_case",
    "get_conditions_use_case",
    "update_condition_use_case",
    "delete_condition_use_case",
    "trigger_escalation_use_case",
]
