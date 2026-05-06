"""Password hashing and validation for SQLAlchemy models."""
from __future__ import annotations

import re
from typing import Any, TypeVar

import bcrypt
from pydantic import SecretStr
from sqlalchemy.types import String, TypeDecorator

T = TypeVar("T", bound="HashedPassword")

# Password requirements
MIN_PASSWORD_LENGTH = 12
PASSWORD_PATTERN = re.compile(
    r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]"
    + f"{{{MIN_PASSWORD_LENGTH},}}$"
)


class PasswordValidationError(ValueError):
    """Raised when a password fails validation."""


class HashedPassword(SecretStr):
    """A password that is hashed using bcrypt.

    This class handles password hashing, verification, and validation.
    """

    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, value: str | bytes | HashedPassword) -> HashedPassword:
        """Validate and hash a password."""
        if isinstance(value, HashedPassword):
            return value

        if isinstance(value, bytes):
            value = value.decode("utf-8")

        if not isinstance(value, str):
            raise TypeError("Password must be a string")

        if not PASSWORD_PATTERN.match(value):
            raise PasswordValidationError(
                f"Password must be at least {MIN_PASSWORD_LENGTH} characters long and contain "
                "at least one uppercase letter, one lowercase letter, one number, and one special character."
            )

        return cls.hash_password(value)

    @classmethod
    def hash_password(cls, password: str) -> HashedPassword:
        """Hash a password using bcrypt."""
        if not password:
            raise ValueError("Password cannot be empty")

        # Generate a salt and hash the password
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
        return cls(hashed.decode("utf-8"))

    def verify(self, password: str) -> bool:
        """Verify a password against the stored hash."""
        if not password:
            return False
        return bcrypt.checkpw(
            password.encode("utf-8"), self.get_secret_value().encode("utf-8")
        )

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, (str, HashedPassword)):
            return False

        if isinstance(other, str):
            return self.verify(other)

        # Compare hashes directly (faster than verifying)
        return self.get_secret_value() == other.get_secret_value()


class PasswordType(TypeDecorator):
    """SQLAlchemy type for storing hashed passwords."""

    impl = String(255)
    cache_ok = True

    def __init__(self, *args: Any, **kwargs: Any):
        super().__init__(*args, **kwargs)

    def process_bind_param(
        self, value: HashedPassword | str | None, dialect: Any
    ) -> str | None:
        """Convert Python value to database value."""
        if value is None:
            return None

        if isinstance(value, str):
            # If we get a string, assume it's already hashed
            return value

        if not isinstance(value, HashedPassword):
            raise TypeError(f"Expected HashedPassword, got {type(value).__name__}")

        return value.get_secret_value()

    def process_result_value(
        self, value: str | None, dialect: Any
    ) -> HashedPassword | None:
        """Convert database value to Python value."""
        if value is None:
            return None
        return HashedPassword(value)

    @property
    def python_type(self) -> type:
        """Return the Python type this type represents."""
        return HashedPassword

    def copy(self, **kw: Any) -> "PasswordType":
        """Create a copy of this type."""
        return PasswordType()
