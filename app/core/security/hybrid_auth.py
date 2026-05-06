"""Hybrid Authentication Service - JWT + Secure Cookies.

This module provides a hybrid authentication approach that supports both
JWT Bearer tokens and secure cookies for maximum flexibility and security.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timezone
from typing import Optional, Dict, Any, TYPE_CHECKING

from fastapi import Request, Response
from jose import JWTError

from app.core.config import Settings
from app.core.models.token import TokenPayload
from app.core.shared_services import get_provider_or_fallback, get_jwt_manager

if TYPE_CHECKING:
    from app.core.security import JWTService


class HybridAuthService:
    """Service for managing hybrid authentication (JWT + Cookies)."""

    def __init__(
        self,
        jwt_manager: Optional["JWTService"] = None,
        settings: Settings | None = None,
        container: Optional[object] = None,
    ) -> None:
        """Initialize HybridAuthService with dependencies.

        Args:
            jwt_manager: Optional explicit JWT manager. If not provided, service will
                         attempt to resolve a DI provider named 'jwt_manager' from
                         `container`, falling back to shared singleton.
            settings: Application settings (injected via DI or passed directly)
            container: Optional dependency-injector container to resolve providers
        """
        # Prefer DI-provided jwt_manager, then explicit arg, then global fallback
        if jwt_manager is None:
            # try resolve from container, fallback to global singleton
            self.jwt_manager = get_provider_or_fallback(
                container, "jwt_manager", get_jwt_manager
            )
        else:
            self.jwt_manager = jwt_manager

        # Keep settings optional for backward compatibility
        self.settings = settings  # Cache settings to avoid repeated calls

    def set_auth_cookies(
        self,
        response: Response,
        access_token: str,
        refresh_token: Optional[str] = None,
        csrf_token: Optional[str] = None,
    ) -> None:
        """Set authentication cookies in the response."""
        if not self.settings or not self.settings.ENABLE_HYBRID_AUTH:
            return

        # Set access token cookie
        response.set_cookie(
            key=self.settings.COOKIE_ACCESS_TOKEN_NAME,
            value=access_token,
            max_age=self.settings.COOKIE_MAX_AGE_ACCESS,
            domain=self.settings.COOKIE_DOMAIN,
            secure=self.settings.COOKIE_SECURE,
            httponly=self.settings.COOKIE_HTTPONLY,
            samesite=self.settings.COOKIE_SAMESITE,
        )

        # Set refresh token cookie if provided
        if refresh_token:
            response.set_cookie(
                key=self.settings.COOKIE_REFRESH_TOKEN_NAME,
                value=refresh_token,
                max_age=self.settings.COOKIE_MAX_AGE_REFRESH,
                domain=self.settings.COOKIE_DOMAIN,
                secure=self.settings.COOKIE_SECURE,
                httponly=self.settings.COOKIE_HTTPONLY,
                samesite=self.settings.COOKIE_SAMESITE,
            )

        # Set CSRF token cookie if enabled
        if csrf_token and self.settings.ENABLE_CSRF_PROTECTION:
            response.set_cookie(
                key=self.settings.CSRF_COOKIE_NAME,
                value=csrf_token,
                max_age=self.settings.COOKIE_MAX_AGE_ACCESS,
                domain=self.settings.COOKIE_DOMAIN,
                secure=self.settings.COOKIE_SECURE,
                httponly=False,  # CSRF token must be readable by JavaScript
                samesite=self.settings.COOKIE_SAMESITE,
            )

    def clear_auth_cookies(self, response: Response) -> None:
        """Clear authentication cookies from the response."""
        if not self.settings or not self.settings.ENABLE_HYBRID_AUTH:
            return

        cookies_to_clear = [
            self.settings.COOKIE_ACCESS_TOKEN_NAME,
            self.settings.COOKIE_REFRESH_TOKEN_NAME,
        ]

        if self.settings.ENABLE_CSRF_PROTECTION:
            cookies_to_clear.append(self.settings.CSRF_COOKIE_NAME)

        for cookie_name in cookies_to_clear:
            response.delete_cookie(
                key=cookie_name,
                domain=self.settings.COOKIE_DOMAIN,
                secure=self.settings.COOKIE_SECURE,
                httponly=self.settings.COOKIE_HTTPONLY,
                samesite=self.settings.COOKIE_SAMESITE,
            )

    def extract_token_from_request(self, request: Request) -> Optional[str]:
        """Extract JWT token from request (Authorization header or cookie)."""
        # Try Authorization header first (Bearer token)
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            return auth_header.split(" ", 1)[1]

        # Fall back to cookie if hybrid auth is enabled
        if self.settings and self.settings.ENABLE_HYBRID_AUTH:
            return request.cookies.get(self.settings.COOKIE_ACCESS_TOKEN_NAME)

        return None

    def generate_csrf_token(self) -> str:
        """Generate a secure CSRF token."""
        return secrets.token_urlsafe(32)

    def validate_csrf_token(self, request: Request) -> bool:
        """Validate CSRF token from request."""
        if (
            not self.settings.ENABLE_CSRF_PROTECTION
            or not self.settings.ENABLE_HYBRID_AUTH
        ):
            return True

        # Get CSRF token from header
        csrf_header = request.headers.get(self.settings.CSRF_HEADER_NAME)
        if not csrf_header:
            return False

        # Get CSRF token from cookie
        csrf_cookie = request.cookies.get(self.settings.CSRF_COOKIE_NAME)
        if not csrf_cookie:
            return False

        # Compare tokens (constant-time comparison)
        return secrets.compare_digest(csrf_header, csrf_cookie)

    async def decode_token_from_request(
        self, request: Request
    ) -> Optional[TokenPayload]:
        """Decode JWT token from request (header or cookie)."""
        token = self.extract_token_from_request(request)
        if not token:
            return None

        try:
            # Use jwt_manager if available; if not, return None (backward-compatible)
            if not self.jwt_manager:
                return None
            return await self.jwt_manager.decode_token(token)
        except JWTError:
            return None

    def is_token_expired(self, token_payload: Dict[str, Any]) -> bool:
        """Check if token is expired."""
        exp = token_payload.get("exp")
        if not exp:
            return False

        return datetime.now(timezone.utc).timestamp() > exp

    def should_refresh_token(self, token_payload: Dict[str, Any]) -> bool:
        """Check if token should be refreshed (expiring soon)."""
        exp = token_payload.get("exp")
        if not exp:
            return False

        # Refresh if token expires within 5 minutes
        refresh_threshold = 300  # 5 minutes
        return (exp - datetime.now(timezone.utc).timestamp()) < refresh_threshold
