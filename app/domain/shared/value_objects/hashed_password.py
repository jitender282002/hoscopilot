from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from app.domain.shared.exceptions import InvalidPasswordError

if TYPE_CHECKING:
    from app.core.security import Argon2PasswordService


@dataclass(frozen=True, slots=True)
class HashedPassword:
    """Value object representing a hashed password.

    Rules:
    - Must be a string of at least 30 characters (hashed)
    - Immutable once created
    - Provides verification methods
    """

    value: str

    def __post_init__(self):
        if not isinstance(self.value, str):
            raise TypeError("HashedPassword.value must be a string")

        # Prevent someone accidentally storing plaintext
        if len(self.value) < 30:
            raise InvalidPasswordError(
                "HashedPassword looks too short — hashing may have failed"
            )

    @classmethod
    def from_plain(
        cls, plain_password: str, password_service: Argon2PasswordService
    ) -> HashedPassword:
        if not isinstance(plain_password, str):
            raise TypeError("Password must be a string")

        if len(plain_password) < 8:
            raise InvalidPasswordError("Password must be at least 8 characters long")

        hashed = password_service.hash(plain_password)
        return cls(hashed)

    @staticmethod
    def create(password: str) -> "HashedPassword":
        if not isinstance(password, str):
            raise TypeError("Password must be a string")

        if len(password) < 8:
            raise InvalidPasswordError("Password must be at least 8 characters long")

        # Use Argon2 directly since we don't have Argon2PasswordService in CLI context
        from argon2 import PasswordHasher

        ph = PasswordHasher()
        hashed_value = ph.hash(password)
        return HashedPassword(hashed_value)

    def verify(
        self, plain_password: str, password_service: Argon2PasswordService
    ) -> bool:
        """Verify a plain password against stored hash"""
        return password_service.verify(plain_password, self.value)

    def raw(self) -> str:
        """Explicit access when needed (preferred over .value access)"""
        return self.value

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return f"HashedPassword('{self.value[:10]}...')"
