import logging
from typing import Any, Optional

from dependency_injector.wiring import inject, Provide
from fastapi import Request, status, Depends
from fastapi.exceptions import RequestValidationError, HTTPException
from fastapi.responses import JSONResponse

from app.bootstrap.application import ApplicationContainer
from app.core.config import Settings
from app.core.exceptions import AppException
from app.core.middleware.security_config import SecurityConfig
from app.core.responses.factory import ResponseFactory

logger = logging.getLogger(__name__)


@inject
def get_error_response(
    status_code: int,  # This parameter will receive the status code from status.HTTP_*
    message: str,
    error_code: Optional[str] = None,
    meta: Optional[dict[str, Any]] = None,
    headers: Optional[dict[str, str]] = None,
    settings: Settings = Depends(Provide[ApplicationContainer.settings]),
) -> JSONResponse:
    """Generate a standardized error response with security headers.

    DEPRECATED: Prefer raising AppException or using ResponseFactory directly.
    """
    if error_code is None:
        error_code = f"HTTP_{status_code}"

    # Use ResponseFactory to generate standardized error
    response = ResponseFactory.error(
        message=message,
        code=error_code,
        status_code=status_code,
        details=meta,
        headers=headers,
    )

    # Add Security Headers manually since ResponseFactory builds JSONReponse
    # but might not inject all env-specific security headers unless we wrap it.
    # Actually ResponseFactory takes headers. Let's merge them.
    security_headers = SecurityConfig.get_headers(settings.ENV)

    # Update response headers
    for key, value in security_headers.items():
        response.headers[key] = value

    return response


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    """Handle all custom AppExceptions globally."""
    settings: Settings = request.app.state.settings

    # Log the exception
    logger.warning(
        f"Application exception: {str(exc.detail)}",
        extra={
            "error_code": exc.code,
            "path": request.url.path,
            "method": request.method,
        },
    )

    # Prepare details
    details = exc.meta or {}
    request_id = getattr(request.state, "request_id", None)
    if request_id:
        details["request_id"] = request_id

    return ResponseFactory.error(
        message=str(exc.detail),
        code=exc.code,
        status_code=exc.status_code,
        details=details,
        headers=exc.headers,
    )


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Handle FastAPI HTTPExceptions."""
    request_id = getattr(request.state, "request_id", None)

    # Determine code and message
    if isinstance(exc.detail, dict):
        message = exc.detail.get("message", str(exc.detail))
        code = exc.detail.get("code", f"HTTP_{exc.status_code}")
        details = exc.detail.get("details", {})
    else:
        message = str(exc.detail)
        code = f"HTTP_{exc.status_code}"
        details = {}

    if request_id:
        details["request_id"] = request_id

    return ResponseFactory.error(
        message=message,
        code=code,
        status_code=exc.status_code,
        details=details,
        headers=dict(exc.headers) if exc.headers else None,
    )


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Handle request validation errors."""
    settings: Settings = request.app.state.settings
    request_id = getattr(request.state, "request_id", None)

    # Format errors
    errors = []
    for error in exc.errors():
        # Handle JSON decode errors more gracefully
        error_type = error.get("type", "")
        error_msg = error.get("msg", "")
        error_loc = error.get("loc", [])
        
        # For JSON decode errors, provide a clearer message
        if error_type == "json_invalid":
            field_name = ".".join(str(x) for x in error_loc if x != "body")
            # If field is a number (character position), it's a JSON parsing error
            if field_name.isdigit():
                error_msg = f"Invalid JSON format at position {field_name}. Please check your JSON syntax."
                field_name = "body"
            else:
                error_msg = f"Invalid JSON in field '{field_name}': {error_msg}"
        else:
            field_name = ".".join(str(x) for x in error_loc if x != "body")
        
        errors.append(
            {
                "field": field_name or "body",
                "message": error_msg,
                "type": error_type,
            }
        )

    details = {"errors": errors, "error_count": len(errors)}

    if request_id:
        details["request_id"] = request_id

    # Log validation failure with more context
    logger.warning(
        f"Validation failed for {request.method} {request.url.path}: {len(errors)} errors",
        extra={
            "path": request.url.path,
            "method": request.method,
            "errors": errors,
        }
    )

    return ResponseFactory.error(
        message="Request validation failed",
        code="VALIDATION_ERROR",
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        details=details,
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle unhandled exceptions."""
    settings: Settings = request.app.state.settings
    request_id = getattr(request.state, "request_id", None)

    # Handle specific exception types with appropriate status codes
    if isinstance(exc, ValueError):
        # ValueError typically indicates bad input or resource not found
        logger.warning(
            f"ValueError in {request.url.path}: {str(exc)}",
            extra={"path": request.url.path, "method": request.method},
        )

        details = {"type": "ValueError"}
        if request_id:
            details["request_id"] = request_id

        # Check if it's a "not found" error
        error_msg = str(exc).lower()
        if "not found" in error_msg or "does not exist" in error_msg:
            return ResponseFactory.error(
                message=str(exc),
                code="RESOURCE_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
                details=details,
            )
        else:
            return ResponseFactory.error(
                message=str(exc),
                code="INVALID_INPUT",
                status_code=status.HTTP_400_BAD_REQUEST,
                details=details,
            )

    elif isinstance(exc, PermissionError):
        # PermissionError indicates authorization failure
        logger.warning(
            f"PermissionError in {request.url.path}: {str(exc)}",
            extra={"path": request.url.path, "method": request.method},
        )

        details = {"type": "PermissionError"}
        if request_id:
            details["request_id"] = request_id

        return ResponseFactory.error(
            message=str(exc),
            code="PERMISSION_DENIED",
            status_code=status.HTTP_403_FORBIDDEN,
            details=details,
        )

    # Log critical error for truly unhandled exceptions
    logger.error(
        f"Unhandled exception: {str(exc)}",
        exc_info=exc,
        extra={"path": request.url.path},
    )

    details = {"type": exc.__class__.__name__}
    if request_id:
        details["request_id"] = request_id

    if settings.ENV in ["development", "test"]:
        details["error"] = str(exc)

    return ResponseFactory.error(
        message="An unexpected error occurred",
        code="INTERNAL_SERVER_ERROR",
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        details=details,
    )
