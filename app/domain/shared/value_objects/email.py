from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable, Optional, FrozenSet

from app.core.config import get_settings
from app.domain.shared.exceptions import InvalidEmailError

_EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


# Alias for backward compatibility
EmailValidationError = InvalidEmailError


@dataclass(frozen=True, slots=True)
class Email:
    """Value object representing an email address.

    Rules:
    - Must be a valid email format
    - Domain check against allowed list (if configured)
    - Immutable once created
    """

    value: str
    _allowed_domains: FrozenSet[str] = field(default_factory=frozenset, repr=False, hash=False, compare=False)

    def __post_init__(self):
        if not isinstance(self.value, str):
            raise TypeError("Email must be a string")

        if not _EMAIL_REGEX.match(self.value):
            raise InvalidEmailError(f"Invalid email address: {self.value}")

        self._validate_domain()

    @property
    def domain(self) -> str:
        """Extract domain from email."""
        return self.value.split("@")[1].lower()

    def _validate_domain(self) -> None:
        """Internal domain validation logic."""
        if not self._allowed_domains:
            return

        if self.domain not in self._allowed_domains:
            raise InvalidEmailError(f"Email domain '{self.domain}' is not allowed")

    @classmethod
    def create(cls, value: str, allowed_domains: Optional[Iterable[str]] = None) -> Email:
        """Factory method with domain validation.

        Args:
            value: The email address string.
            allowed_domains: Optional list of allowed domains. If None, loads from settings.
        """
        if allowed_domains is None:
            settings = get_settings()
            domains = settings.ALLOWED_EMAIL_DOMAINS
        else:
            domains = allowed_domains

        return cls(value=value, _allowed_domains=frozenset(d.lower() for d in domains))

    def with_allowed_domains(self, domains: Iterable[str]) -> Email:
        """Create new instance with different allowed domains."""
        return self.__class__(value=self.value, _allowed_domains=frozenset(d.lower() for d in domains))

    def raw(self) -> str:
        return self.value

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return f"Email({self.value!r})"
