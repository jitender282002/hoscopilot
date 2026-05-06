"""
Tracing Decorators for Function and Method Instrumentation
- Automatic span creation for functions
- Async function support
- Custom attributes
- Error handling
"""

from __future__ import annotations

import functools
from typing import Any, Callable, Dict, Optional, TypeVar
from typing import Awaitable

from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode
from opentelemetry.util.types import AttributeValue

from .tracing_service import TracingService

F = TypeVar("F", Callable[..., Any], Callable[..., Awaitable[Any]])


def trace_function(
    service: Optional[TracingService] = None,
    name: Optional[str] = None,
    kind: trace.SpanKind = trace.SpanKind.INTERNAL,
    attributes: Optional[Dict[str, AttributeValue]] = None,
    include_args: bool = False,
    include_result: bool = False,
    exclude_args: Optional[list[str]] = None,
):
    """
    Decorator to trace function execution.

    Args:
        service: Tracing service instance (optional, will try to get from context)
        name: Custom span name (defaults to function name)
        kind: Span kind (defaults to INTERNAL)
        attributes: Additional span attributes
        include_args: Include function arguments in span attributes
        include_result: Include function result in span attributes
        exclude_args: List of argument names to exclude from tracing
    """

    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Get tracing service
            tracing_service = service or _get_tracing_service_from_context()
            if not tracing_service or not tracing_service._initialized:
                return func(*args, **kwargs)

            # Generate span name
            span_name = name or f"{func.__module__}.{func.__qualname__}"

            # Build attributes
            span_attributes = dict(attributes or {})

            if include_args:
                safe_args = _sanitize_function_args(args, kwargs, exclude_args)
                span_attributes.update(safe_args)

            # Create span and execute function
            with tracing_service.create_span(
                name=span_name,
                kind=kind,
                attributes=span_attributes,
            ) as span:
                if span is None:
                    return func(*args, **kwargs)

                try:
                    result = func(*args, **kwargs)

                    # Add result to span if enabled
                    if include_result:
                        result_attr = _serialize_result(result)
                        if result_attr is not None:
                            span.set_attribute("function.result", result_attr)

                    # Add success status
                    span.set_status(Status(StatusCode.OK))

                    return result

                except Exception as e:
                    # Record exception
                    tracing_service.record_exception(e)
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    raise

        return wrapper  # type: ignore

    return decorator


def trace_async_function(
    service: Optional[TracingService] = None,
    name: Optional[str] = None,
    kind: trace.SpanKind = trace.SpanKind.INTERNAL,
    attributes: Optional[Dict[str, AttributeValue]] = None,
    include_args: bool = False,
    include_result: bool = False,
    exclude_args: Optional[list[str]] = None,
):
    """
    Decorator to trace async function execution.

    Args:
        service: Tracing service instance (optional, will try to get from context)
        name: Custom span name (defaults to function name)
        kind: Span kind (defaults to INTERNAL)
        attributes: Additional span attributes
        include_args: Include function arguments in span attributes
        include_result: Include function result in span attributes
        exclude_args: List of argument names to exclude from tracing
    """

    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # Get tracing service
            tracing_service = service or _get_tracing_service_from_context()
            if not tracing_service or not tracing_service._initialized:
                return await func(*args, **kwargs)

            # Generate span name
            span_name = name or f"{func.__module__}.{func.__qualname__}"

            # Build attributes
            span_attributes = dict(attributes or {})

            if include_args:
                safe_args = _sanitize_function_args(args, kwargs, exclude_args)
                span_attributes.update(safe_args)

            # Create span and execute function
            with tracing_service.create_span(
                name=span_name,
                kind=kind,
                attributes=span_attributes,
            ) as span:
                if span is None:
                    return await func(*args, **kwargs)

                try:
                    result = await func(*args, **kwargs)

                    # Add result to span if enabled
                    if include_result:
                        result_attr = _serialize_result(result)
                        if result_attr is not None:
                            span.set_attribute("function.result", result_attr)

                    # Add success status
                    span.set_status(Status(StatusCode.OK))

                    return result

                except Exception as e:
                    # Record exception
                    tracing_service.record_exception(e)
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    raise

        return wrapper  # type: ignore

    return decorator


def trace_database_operation(
    service: Optional[TracingService] = None,
    operation_type: Optional[str] = None,
):
    """
    Decorator specifically for database operations.

    Args:
        service: Tracing service instance
        operation_type: Type of database operation (select, insert, update, delete)
    """

    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            tracing_service = service or _get_tracing_service_from_context()
            if not tracing_service or not tracing_service._initialized:
                return await func(*args, **kwargs)

            # Extract operation details
            operation = operation_type or _extract_operation_type(func.__name__)

            attributes = {
                "db.operation": operation,
                "db.system": "postgresql",
                "db.statement": func.__qualname__,
            }

            return await trace_async_function(
                service=tracing_service,
                name=f"db.{operation}",
                kind=trace.SpanKind.CLIENT,
                attributes=attributes,
                include_args=False,  # Don't include DB args for security
                include_result=False,
            )(func)(*args, **kwargs)

        return wrapper  # type: ignore

    return decorator


def trace_cache_operation(
    service: Optional[TracingService] = None,
    operation_type: Optional[str] = None,
):
    """
    Decorator specifically for cache operations.

    Args:
        service: Tracing service instance
        operation_type: Type of cache operation (get, set, delete, invalidate)
    """

    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            tracing_service = service or _get_tracing_service_from_context()
            if not tracing_service or not tracing_service._initialized:
                return await func(*args, **kwargs)

            # Extract operation details
            operation = operation_type or _extract_cache_operation_type(func.__name__)

            attributes = {
                "cache.operation": operation,
                "cache.system": "redis",
            }

            # Add cache key if available
            if args and len(args) > 1:
                attributes["cache.key"] = str(args[1])

            return await trace_async_function(
                service=tracing_service,
                name=f"cache.{operation}",
                kind=trace.SpanKind.CLIENT,
                attributes=attributes,
                include_args=False,
                include_result=False,
            )(func)(*args, **kwargs)

        return wrapper  # type: ignore

    return decorator


def trace_external_service_call(
    service: Optional[TracingService] = None,
    service_name: Optional[str] = None,
    endpoint: Optional[str] = None,
):
    """
    Decorator for external service calls (API calls, etc.).

    Args:
        service: Tracing service instance
        service_name: Name of the external service
        endpoint: Endpoint being called
    """

    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            tracing_service = service or _get_tracing_service_from_context()
            if not tracing_service or not tracing_service._initialized:
                return await func(*args, **kwargs)

            attributes = {
                "http.method": "POST",  # Default, can be overridden
                "net.peer.name": service_name or "unknown",
            }

            if endpoint:
                attributes["http.url"] = endpoint

            return await trace_async_function(
                service=tracing_service,
                name=f"external.{service_name or 'service'}",
                kind=trace.SpanKind.CLIENT,
                attributes=attributes,
                include_args=False,
                include_result=False,
            )(func)(*args, **kwargs)

        return wrapper  # type: ignore

    return decorator


# Helper functions

def _get_tracing_service_from_context() -> Optional[TracingService]:
    """Try to get tracing service from application context."""
    try:
        # This would need to be implemented based on your DI container
        # For now, return None and let the decorator skip tracing
        return None
    except Exception:
        return None


def _sanitize_function_args(
    args: tuple,
    kwargs: dict,
    exclude_args: Optional[list[str]] = None
) -> Dict[str, AttributeValue]:
    """Sanitize function arguments for tracing."""
    exclude = exclude_args or []
    sensitive_keys = {"password", "token", "secret", "key", "auth", "credential"}

    safe_args = {}

    # Handle positional arguments (skip self for methods)
    for i, arg in enumerate(args):
        if i == 0 and hasattr(arg, "__self__"):  # Skip self for methods
            continue
        safe_args[f"arg.{i}"] = _sanitize_value(arg)

    # Handle keyword arguments
    for key, value in kwargs.items():
        if key.lower() in sensitive_keys or key in exclude:
            safe_args[key] = "***"
        else:
            safe_args[key] = _sanitize_value(value)

    return safe_args


def _sanitize_value(value: Any) -> str:
    """Sanitize a value for tracing."""
    try:
        # Convert to string and limit length
        str_value = str(value)
        if len(str_value) > 200:
            return str_value[:200] + "..."
        return str_value
    except Exception:
        return "<serialization_error>"


def _serialize_result(result: Any) -> Optional[str]:
    """Serialize function result for tracing."""
    try:
        # Convert to string and limit length
        str_result = str(result)
        if len(str_result) > 500:
            return str_result[:500] + "..."
        return str_result
    except Exception:
        return None


def _extract_operation_type(func_name: str) -> str:
    """Extract database operation type from function name."""
    func_lower = func_name.lower()
    if "select" in func_lower or "get" in func_lower or "find" in func_lower:
        return "select"
    elif "insert" in func_lower or "create" in func_lower or "add" in func_lower:
        return "insert"
    elif "update" in func_lower or "modify" in func_lower:
        return "update"
    elif "delete" in func_lower or "remove" in func_lower:
        return "delete"
    else:
        return "unknown"


def _extract_cache_operation_type(func_name: str) -> str:
    """Extract cache operation type from function name."""
    func_lower = func_name.lower()
    if "get" in func_lower:
        return "get"
    elif "set" in func_lower:
        return "set"
    elif "delete" in func_lower or "del" in func_lower:
        return "delete"
    elif "invalidate" in func_lower or "clear" in func_lower:
        return "invalidate"
    else:
        return "unknown"
