"""Centralized password validation utilities.

This module provides consistent password validation across all DTOs and use cases
to ensure security requirements are uniformly enforced.
"""

from __future__ import annotations

import re
from typing import Final

# Password validation constants
MIN_LENGTH: Final[int] = 8
MAX_LENGTH: Final[int] = 100


class PasswordValidationError(Exception):
    """Raised when password validation fails."""
    pass


def validate_password_strength(password: str) -> str:
    """
    Validate password strength according to security requirements.

    Requirements (5 total):
    1. Minimum 8 characters
    2. At least 1 uppercase letter
    3. At least 1 lowercase letter
    4. At least 1 digit
    5. At least 1 special character

    Args:
        password: The password to validate

    Returns:
        The validated password (unchanged)

    Raises:
        PasswordValidationError: If password doesn't meet requirements
    """
    if len(password) < MIN_LENGTH:
        raise PasswordValidationError(f"Password must be at least {MIN_LENGTH} characters")

    if len(password) > MAX_LENGTH:
        raise PasswordValidationError(f"Password must be no more than {MAX_LENGTH} characters")

    if not any(c.isupper() for c in password):
        raise PasswordValidationError("Password must contain at least one uppercase letter")

    if not any(c.islower() for c in password):
        raise PasswordValidationError("Password must contain at least one lowercase letter")

    if not any(c.isdigit() for c in password):
        raise PasswordValidationError("Password must contain at least one number")

    if not any(not c.isalnum() for c in password):
        raise PasswordValidationError("Password must contain at least one special character")

    return password


def get_password_requirements_description() -> str:
    """
    Get human-readable description of password requirements.

    Returns:
        String describing password requirements
    """
    return (
        f"Password must be {MIN_LENGTH}-{MAX_LENGTH} characters and include "
        "at least 1 uppercase letter, 1 lowercase letter, 1 number, and 1 special character"
    )


def is_strong_password(password: str) -> bool:
    """
    Check if password meets strength requirements without raising exceptions.

    Args:
        password: The password to check

    Returns:
        True if password meets all requirements, False otherwise
    """
    try:
        validate_password_strength(password)
        return True
    except PasswordValidationError:
        return False


# Common password patterns that should be avoided
WEAK_PATTERNS = [
    r"password",  # Contains "password"
    r"123456",  # Sequential numbers
    r"qwerty",  # Keyboard sequence
    r"abc123",  # Common pattern
    r"admin",  # Contains "admin"
    r"letmein",  # Common phrase
    r"welcome",  # Common word
]


def check_common_patterns(password: str) -> None:
    """
    Check for common weak password patterns.

    Args:
        password: The password to check

    Raises:
        PasswordValidationError: If password contains common weak patterns
    """
    password_lower = password.lower()

    for pattern in WEAK_PATTERNS:
        if re.search(pattern, password_lower):
            raise PasswordValidationError(
                "Password contains common patterns that are easily guessable. "
                "Please choose a more secure password."
            )


def validate_password_comprehensive(password: str) -> str:
    """
    Comprehensive password validation including strength and pattern checks.

    Args:
        password: The password to validate

    Returns:
        The validated password (unchanged)

    Raises:
        PasswordValidationError: If password doesn't meet requirements
    """
    # First check basic strength requirements
    validate_password_strength(password)

    # Then check for common weak patterns
    check_common_patterns(password)

    return password
