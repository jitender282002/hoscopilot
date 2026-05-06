"""Centralized security configuration for headers and policies."""

from typing import Dict, Optional


class SecurityConfig:
    """Declarative security configuration for all environments."""

    # Base security headers (shared across all environments)
    BASE_HEADERS = {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "X-XSS-Protection": "1; mode=block",
        "Referrer-Policy": "same-origin",
    }

    # Environment-specific CSP policies
    ENV_POLICIES = {
        "development": {
            "Content-Security-Policy": (
                "default-src 'self' 'unsafe-inline' 'unsafe-eval' localhost:* 127.0.0.1:* 0.0.0.0:* data: blob:; "
                "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net; "
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "img-src 'self' data: https://fastapi.tiangolo.com; "
                "font-src 'self'; "
                "connect-src 'self' localhost:* 127.0.0.1:* 0.0.0.0:* https://cdn.jsdelivr.net; "
            ),
            "X-Debug-Mode": "true",
        },
        "test": {
            "Content-Security-Policy": (
                "default-src 'self' 'unsafe-inline' 'unsafe-eval' localhost:*; "
                "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net; "
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "img-src 'self' data: https://fastapi.tiangolo.com; "
                "font-src 'self'; "
                "connect-src 'self' localhost:* https://cdn.jsdelivr.net; "
            ),
            "X-Debug-Mode": "true",
        },
        "production": {
            "Content-Security-Policy": (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "img-src 'self' data: https://fastapi.tiangolo.com; "
                "font-src 'self'; "
                "connect-src 'self'; "
            ),
        },
    }

    @staticmethod
    def get_headers(env: Optional[str], hsts_config: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        """Get complete security headers for environment.

        Args:
            env: Environment name (development, test, production)
            hsts_config: Optional HSTS configuration

        Returns:
            Complete security headers dictionary
        """
        env = (env or "production").lower()
        headers = SecurityConfig.BASE_HEADERS.copy()
        headers.update(SecurityConfig.ENV_POLICIES.get(env, SecurityConfig.ENV_POLICIES["production"]))

        if hsts_config:
            headers.update(hsts_config)

        return headers

    @staticmethod
    def get_hsts_header(
        hsts_seconds: int, include_subdomains: bool = False, preload: bool = False
    ) -> Dict[str, str]:
        """Build HSTS header configuration.

        Args:
            hsts_seconds: Max age in seconds
            include_subdomains: Include subdomains in HSTS
            preload: Enable HSTS preload

        Returns:
            HSTS header dictionary
        """
        value = f"max-age={hsts_seconds}"
        if include_subdomains:
            value += "; includeSubDomains"
        if preload:
            value += "; preload"
        return {"Strict-Transport-Security": value}
