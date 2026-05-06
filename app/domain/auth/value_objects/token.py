"""Token-related value objects."""
from __future__ import annotations

from enum import Enum


class TokenType(str, Enum):
    """Token types."""

    ACCESS = "access"
    REFRESH = "refresh"


class TokenPurpose(str, Enum):
    """Token purposes."""

    AUTH = "auth"
    PASSWORD_RESET = "password_reset"
    EMAIL_VERIFICATION = "email_verification"
    API_KEY = "api_key"
