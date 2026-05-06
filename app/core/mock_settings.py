"""Centralized mock settings utility with improved fallback handling.

This module provides a robust fallback system for when the main settings
module cannot be imported (e.g., during documentation generation, testing,
or when the module is imported outside the application context).
"""

from __future__ import annotations

import logging
import os
import sys
from dataclasses import dataclass
from typing import Any, Dict, Optional, Set


@dataclass
class MockSettingsConfig:
    """Configuration for mock settings behavior."""

    # Core settings that should always be available
    ENABLE_HYBRID_AUTH: bool = True
    ENABLE_CSRF_PROTECTION: bool = True
    COOKIE_ACCESS_TOKEN_NAME: str = "access_token"
    CSRF_HEADER_NAME: str = "X-CSRF-Token"
    COOKIE_SECURE: bool = True
    JWT_ACCESS_TOKEN_EXPIRE_SECONDS: int = 900

    # Project metadata
    PROJECT_NAME: str = "Acuron.AI Backend"
    VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Security settings
    JWT_ALGORITHM: str = "RS256"
    JWT_ISSUER: str = "https://acuron.ai/auth"
    JWT_AUDIENCE: str = "acuron-application"

    # Cookie settings
    COOKIE_REFRESH_TOKEN_NAME: str = "refresh_token"
    COOKIE_DOMAIN: Optional[str] = None
    COOKIE_HTTPONLY: bool = True
    COOKIE_SAMESITE: str = "strict"
    COOKIE_MAX_AGE_ACCESS: int = 900
    COOKIE_MAX_AGE_REFRESH: int = 604800

    # CSRF settings
    CSRF_COOKIE_NAME: str = "csrf_token"

    # Email settings
    EMAIL_RESET_TOKEN_EXPIRE_MINUTES: int = 30
    SECRET_KEY: str = "your-secret-key-change-in-production"

    # CORS settings
    CORS_ORIGINS: list = None
    ALLOWED_HOSTS: list = None

    # Rate limiting
    RATE_LIMIT: str = "100/minute"
    AUTH_RATE_LIMIT: str = "5/minute"

    # Database
    DATABASE_URL: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/acuron_db"
    )
    SQLALCHEMY_ECHO: bool = False

    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: str = ""

    # Cache
    CACHE_DEFAULT_TTL_MINUTES: int = 15
    CACHE_DASHBOARD_TTL_HOURS: int = 1
    CACHE_SESSION_TTL_HOURS: int = 24
    CACHE_QUERY_TTL_MINUTES: int = 15
    CACHE_ENABLED: bool = True
    CACHE_SERIALIZER: str = "json"

    # Frontend
    FRONTEND_URL: str = "https://devadmin.acuron.ai"
    ORG_FRONTEND_URL: Optional[str] = None
    
    @property
    def EFFECTIVE_ORG_FRONTEND_URL(self) -> str:
        """Get the effective organization frontend URL with fallback."""
        return self.ORG_FRONTEND_URL or self.FRONTEND_URL

    # Audit
    AUDIT_LOG_RETENTION_DAYS: int = 365
    ALERT_EMAIL: str = "alerts@acuron.ai"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    RELOAD: bool = True
    SSL_CERT: str = ""
    SSL_KEY: str = ""

    def __post_init__(self):
        """Initialize list defaults after dataclass creation."""
        if self.CORS_ORIGINS is None:
            self.CORS_ORIGINS = ["http://localhost:3000", "https://*.acuron.ai"]
        if self.ALLOWED_HOSTS is None:
            self.ALLOWED_HOSTS = ["*.acuron.ai", "localhost", "127.0.0.1"]


class MockSettings:
    """Enhanced mock settings with validation and environment override support."""

    def __init__(self, config: Optional[MockSettingsConfig] = None):
        """Initialize mock settings with optional configuration."""
        self._config = config or MockSettingsConfig()
        self._logger = self._setup_logger()
        self._validated_settings: Optional[Dict[str, Any]] = None

        # Validate settings on initialization
        self._validate_all_settings()

        # Override config with validated values for direct attribute access
        for attr_name, validated_value in self._validated_settings.items():
            if hasattr(self._config, attr_name):
                setattr(self._config, attr_name, validated_value)

    def __getattribute__(self, name: str) -> Any:
        """Get setting with validation and environment override support."""
        # Handle internal attributes normally to avoid recursion issues
        if name.startswith("_"):
            return super().__getattribute__(name)

        # Handle method calls normally
        if name in (
                "get_all_settings",
                "validate_required_settings",
                "get_setting_info",
                "_setup_logger",
                "_validate_all_settings",
                "_validate_setting",
                "_get_env_override",
                "_convert_env_value",
                "_get_safe_default",
        ):
            return super().__getattribute__(name)

        # For all other attributes, apply validation and environment override
        try:
            config = super().__getattribute__("_config")
            validated_settings = super().__getattribute__("_validated_settings")

            # First check if we have a validated setting
            if validated_settings and name in validated_settings:
                validated_value = validated_settings[name]
            else:
                # Fallback to config value and validate it
                if hasattr(config, name):
                    raw_value = getattr(config, name)
                    validate_setting = super().__getattribute__("_validate_setting")
                    validated_value = validate_setting(name, raw_value)
                    # Cache the validated value
                    if validated_settings is None:
                        super().__setattr__("_validated_settings", {})
                        validated_settings = super().__getattribute__(
                            "_validated_settings"
                        )
                    validated_settings[name] = validated_value
                else:
                    raise AttributeError(
                        f"'{self.__class__.__name__}' object has no attribute '{name}'"
                    )

            # Check for environment override
            get_env_override = super().__getattribute__("_get_env_override")
            env_value = get_env_override(name)
            if env_value is not None:
                convert_env_value = super().__getattribute__("_convert_env_value")
                return convert_env_value(name, env_value, validated_value)

            return validated_value
        except Exception:
            # Fallback to normal attribute access if something goes wrong
            return super().__getattribute__(name)

    def _setup_logger(self) -> logging.Logger:
        """Setup logger for mock settings."""
        logger = logging.getLogger(__name__)
        if not logger.handlers:
            handler = logging.StreamHandler(sys.stdout)
            formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger

    def _validate_all_settings(self) -> None:
        """Validate all mock settings and cache the results."""
        self._validated_settings = {}

        # Validate each setting
        for attr_name in dir(self._config):
            if not attr_name.startswith("_"):
                value = getattr(self._config, attr_name)
                if not callable(value):
                    validated_value = self._validate_setting(attr_name, value)
                    self._validated_settings[attr_name] = validated_value

    def _validate_setting(self, name: str, value: Any) -> Any:
        """Validate an individual setting."""
        try:
            # Type-specific validation
            if name.endswith("_SECONDS") and isinstance(value, int):
                if value < 0:
                    self._logger.warning(
                        f"Setting {name} should be positive, got {value}"
                    )
                    return max(0, value)

            elif (name.endswith("_PORT") or name == "PORT") and isinstance(value, int):
                if not (1 <= value <= 65535):
                    self._logger.warning(
                        f"Port setting {name} out of range, got {value}"
                    )
                    return 8000  # Default fallback port

            elif name.endswith("_EMAIL") and isinstance(value, str):
                if "@" not in value or "." not in value.split("@")[-1]:
                    self._logger.warning(f"Invalid email format for {name}: {value}")
                    return "alerts@acuron.ai"  # Default email

            elif name.endswith("_URL") and isinstance(value, str):
                # Special case for database URLs which don't start with http(s)
                if name == "DATABASE_URL":
                    # Database URLs have different format, just validate it's not empty
                    if not value:
                        self._logger.warning(f"Database URL {name} cannot be empty")
                        return "postgresql+psycopg://postgres:postgres@localhost:5432/acuron_db"
                elif not (value.startswith("http://") or value.startswith("https://")):
                    self._logger.warning(
                        f"URL setting {name} should start with http(s)://, got {value}"
                    )
                    # Don't modify, just warn

            elif name in (
                    "ENABLE_HYBRID_AUTH",
                    "ENABLE_CSRF_PROTECTION",
                    "COOKIE_SECURE",
                    "COOKIE_HTTPONLY",
                    "CACHE_ENABLED",
                    "DEBUG",
                    "RELOAD",
            ):
                if not isinstance(value, bool):
                    self._logger.warning(
                        f"Boolean setting {name} should be bool, got {type(value)}"
                    )
                    return bool(value)

            elif isinstance(value, list):
                # Ensure list is not empty for critical settings
                if name in ("CORS_ORIGINS", "ALLOWED_HOSTS") and not value:
                    self._logger.warning(f"List setting {name} cannot be empty")
                    return (
                        ["localhost"]
                        if name == "ALLOWED_HOSTS"
                        else ["http://localhost:3000"]
                    )

            return value

        except Exception as e:
            self._logger.error(f"Error validating setting {name}: {e}")
            # Return a safe default
            return self._get_safe_default(name)

    def _get_safe_default(self, name: str) -> Any:
        """Get a safe default value for a setting."""
        safe_defaults = {
            "ENABLE_HYBRID_AUTH": True,
            "ENABLE_CSRF_PROTECTION": True,
            "COOKIE_SECURE": True,
            "COOKIE_HTTPONLY": True,
            "CACHE_ENABLED": True,
            "DEBUG": False,
            "RELOAD": False,
            "PORT": 8000,
            "JWT_ACCESS_TOKEN_EXPIRE_SECONDS": 900,
            "PROJECT_NAME": "Acuron.AI Backend",
            "VERSION": "1.0.0",
            "CORS_ORIGINS": ["http://localhost:3000"],
            "ALLOWED_HOSTS": ["localhost"],
            "ALERT_EMAIL": "alerts@acuron.ai",
            "DATABASE_URL": "postgresql+psycopg://postgres:postgres@localhost:5432/acuron_db",
        }
        return safe_defaults.get(name, None)

    def _get_env_override(self, name: str) -> Optional[str]:
        """Get environment variable override for a setting."""
        # Try exact name match
        env_value = os.getenv(name)
        if env_value is not None:
            return env_value

        # Try with common prefixes
        for prefix in ["ACURON_", ""]:
            env_name = f"{prefix}{name}"
            env_value = os.getenv(env_name)
            if env_value is not None:
                return env_value

        return None

    def _convert_env_value(self, name: str, env_value: str, fallback: Any) -> Any:
        """Convert environment string value to appropriate type."""
        try:
            # Boolean conversion
            if isinstance(fallback, bool):
                return env_value.lower() in ("true", "1", "yes", "on", "enabled")

            # Integer conversion
            elif isinstance(fallback, int):
                return int(env_value)

            # Float conversion
            elif isinstance(fallback, float):
                return float(env_value)

            # List conversion (comma-separated)
            elif isinstance(fallback, list):
                return [item.strip() for item in env_value.split(",") if item.strip()]

            # String conversion (default)
            else:
                return env_value

        except (ValueError, TypeError) as e:
            self._logger.warning(
                f"Failed to convert env value for {name}: {e}, using fallback"
            )
            return fallback

    def get_all_settings(self) -> Dict[str, Any]:
        """Get all settings as a dictionary."""
        if self._validated_settings:
            return self._validated_settings.copy()

        settings = {}
        for attr_name in dir(self._config):
            if not attr_name.startswith("_") and not callable(
                getattr(self._config, attr_name)
            ):
                settings[attr_name] = getattr(self, attr_name)
        return settings

    def validate_required_settings(self, required: Set[str]) -> Dict[str, bool]:
        """Validate that all required settings are available."""
        results = {}
        for setting_name in required:
            try:
                value = getattr(self, setting_name)
                results[setting_name] = value is not None
            except AttributeError:
                results[setting_name] = False
                self._logger.error(f"Required setting {setting_name} is missing")
        return results

    def get_setting_info(self, name: str) -> Dict[str, Any]:
        """Get detailed information about a setting."""
        try:
            value = getattr(self, name)
            env_override = self._get_env_override(name)

            return {
                "name": name,
                "value": value,
                "type": type(value).__name__,
                "env_override": env_override,
                "source": "environment" if env_override is not None else "mock_default",
                "validated": self._validated_settings
                             and name in self._validated_settings,
            }
        except AttributeError as e:
            return {
                "name": name,
                "error": str(e),
                "source": "error",
            }


# Global instance for easy access
_mock_settings_instance: Optional[MockSettings] = None


def get_mock_settings(config: Optional[MockSettingsConfig] = None) -> MockSettings:
    """Get or create the global mock settings instance."""
    global _mock_settings_instance
    if _mock_settings_instance is None:
        _mock_settings_instance = MockSettings(config)
    return _mock_settings_instance


def create_mock_settings_with_overrides(overrides: Dict[str, Any]) -> MockSettings:
    """Create mock settings with custom overrides."""
    config = MockSettingsConfig()

    for name, value in overrides.items():
        if hasattr(config, name):
            setattr(config, name, value)
        else:
            logging.getLogger(__name__).warning(f"Unknown setting in overrides: {name}")

    return MockSettings(config)


# Convenience function for common usage
def get_safe_settings() -> MockSettings:
    """Get mock settings with safe defaults for documentation/testing."""
    safe_overrides = {
        "ENABLE_HYBRID_AUTH": True,
        "ENABLE_CSRF_PROTECTION": True,
        "COOKIE_SECURE": True,
        "DEBUG": False,
        "PROJECT_NAME": "Acuron.AI Backend",
        "VERSION": "1.0.0",
    }
    return create_mock_settings_with_overrides(safe_overrides)
