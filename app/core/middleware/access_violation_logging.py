"""Middleware for enhanced access violation logging."""

from __future__ import annotations

import logging
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.middleware.request_context import request_context_var

logger = logging.getLogger(__name__)


class AccessViolationLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware to log access violations and unauthorized attempts."""

    async def dispatch(
        self, request: Request, call_next: Callable[["Request"], Response]
    ) -> Response:
        """Process request and log access violations."""

        # Set up request context if not already present
        if not request_context_var.get():
            from app.core.middleware.request_context import RequestContext

            context = RequestContext(
                ip=request.client.host if request.client else "unknown",
                ua=request.headers.get("user-agent", "unknown"),
                request_id=request.headers.get("x-request-id", "unknown"),
            )
            request_context_var.set(context)

        # Process the request
        response = await call_next(request)

        # Log access violations (401/403 responses)
        if response.status_code in (401, 403):
            await self._log_access_violation(request, response)

        return response

    async def _log_access_violation(self, request: Request, response: Response) -> None:
        """Log access violation details."""

        try:
            # Get request context
            context = request_context_var.get()
            ip_address = context.ip if context else request.client.host
            user_agent = (
                context.ua if context else request.headers.get("user-agent", "unknown")
            )

            # Extract user info if available from headers
            user_id = None
            user_role = None
            user_type = None

            # Try to get user info from request context (set by auth middleware)
            # We don't decode JWT here - that's the auth middleware's job
            # If user info is needed, it should come from the request state
            user_id = None
            user_role = None
            user_type = None

            # Try to extract from request state if available
            if hasattr(request.state, "user_id"):
                user_id = request.state.user_id
            if hasattr(request.state, "user_role"):
                user_role = request.state.user_role
            if hasattr(request.state, "user_type"):
                user_type = request.state.user_type

            # Create structured log entry
            violation_data = {
                "event_type": "access_violation",
                "status_code": response.status_code,
                "method": request.method,
                "url": str(request.url),
                "path": request.url.path,
                "query_params": dict(request.query_params),
                "ip_address": ip_address,
                "user_agent": user_agent,
                "user_id": user_id,
                "user_role": user_role,
                "user_type": user_type,
                "timestamp": context.timestamp.isoformat()
                if context and context.timestamp
                else None,
                "request_id": context.request_id if context else None,
            }

            # Log based on status code
            if response.status_code == 401:
                logger.warning(
                    "Unauthorized access attempt",
                    extra={
                        "event": "unauthorized_access",
                        "details": violation_data,
                        "severity": "warning",
                    },
                )
            elif response.status_code == 403:
                logger.warning(
                    "Forbidden access attempt",
                    extra={
                        "event": "forbidden_access",
                        "details": violation_data,
                        "severity": "warning",
                    },
                )

            # Log suspicious patterns
            await self._check_suspicious_patterns(violation_data)

        except Exception as e:
            # Don't let logging errors break the request flow
            logger.error(f"Failed to log access violation: {e}")

    async def _check_suspicious_patterns(self, violation_data: dict) -> None:
        """Check for suspicious access patterns and log them."""

        # Check for multiple violations from same IP
        ip_address = violation_data.get("ip_address")
        if ip_address:
            # This is a simplified check - in production, you'd want to use
            # a more sophisticated rate limiting/suspicious activity detection
            # system like Redis or a database
            logger.debug(
                f"Access violation from IP: {ip_address}",
                extra={
                    "event": "ip_violation",
                    "ip_address": ip_address,
                    "user_agent": violation_data.get("user_agent"),
                    "path": violation_data.get("path"),
                },
            )

        # Check for admin endpoint access attempts
        path = violation_data.get("path", "")
        if "/admin" in path or "admin" in path.lower():
            logger.warning(
                "Admin endpoint access violation",
                extra={
                    "event": "admin_access_violation",
                    "severity": "critical",
                    "details": violation_data,
                },
            )

        # Check for role management endpoint attempts
        if "role" in path.lower():
            logger.warning(
                "Role management access violation",
                extra={
                    "event": "role_management_violation",
                    "severity": "critical",
                    "details": violation_data,
                },
            )

        # Check for user enumeration attempts (trying multiple user IDs)
        path_parts = path.split("/")
        for part in path_parts:
            if part.isdigit() and len(part) >= 3:  # Likely a user ID
                logger.warning(
                    "Potential user enumeration attempt",
                    extra={
                        "event": "user_enumeration_attempt",
                        "severity": "warning",
                        "details": violation_data,
                    },
                )
                break
