from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional, Tuple

from app.domain.shared.exceptions import InvalidUsernameError
from .username_reserved import is_reserved_username, get_username_suggestions

_USERNAME_REGEX = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,49}$")


@dataclass(frozen=True, slots=True)
class Username:
    """Value object representing a username.

    Rules:
    - 3–50 characters long
    - Can contain alphanumeric characters, dots, underscores, and hyphens
    - Must start with a letter or number
    - Automatically converted to lowercase
    - Cannot be reserved system words
    - Cannot contain invalid patterns
    """

    value: str
    _suggestions: Optional[list] = None  # Store suggestions if validation fails

    def __post_init__(self):
        if not isinstance(self.value, str):
            raise TypeError("Username must be a string")

        cleaned = self.value.strip().lower()

        # Basic format validation
        if not _USERNAME_REGEX.match(cleaned):
            raise InvalidUsernameError(
                "Username must be 3-50 characters long, start with a letter or number, "
                "and contain only alphanumeric characters, dots, underscores, and hyphens"
            )

        # Reserved words and pattern validation
        is_blocked, reason = is_reserved_username(cleaned)
        if is_blocked:
            suggestions = get_username_suggestions(cleaned)
            # Store suggestions in the object for API responses
            object.__setattr__(self, "_suggestions", suggestions)
            raise InvalidUsernameError(
                f"{reason}. Suggestions: {', '.join(suggestions[:3])}"
            )

        object.__setattr__(self, "value", cleaned)

    @classmethod
    def create_with_validation(cls, username: str) -> Tuple[Optional["Username"], list]:
        """
        Create Username with detailed validation feedback.

        Returns:
            Tuple of (Username or None, list of suggestions)
        """
        try:
            return cls(username), []
        except ValueError as e:
            # Extract suggestions from error message if available
            suggestions = []
            if "Suggestions:" in str(e):
                suggestions_part = str(e).split("Suggestions:")[1].strip()
                suggestions = [s.strip() for s in suggestions_part.split(",")]
            return None, suggestions

    def raw(self) -> str:
        return self.value

    def suggestions(self) -> list:
        """Get alternative username suggestions."""
        return self._suggestions or get_username_suggestions(self.value)

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return f"Username({self.value!r})"
