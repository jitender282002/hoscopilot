"""Base value object class for domain value objects."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar('T')


@dataclass(frozen=True, slots=True)
class ValueObject(Generic[T]):
    """Base class for value objects.

    Value objects are immutable objects that are defined by their values.
    They don't have identity and are equal if their values are equal.
    """

    value: T

    def __post_init__(self):
        """Override in subclasses for validation."""
        pass

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ValueObject):
            return False
        return self.value == other.value

    def __hash__(self) -> int:
        return hash(self.value)

    def __str__(self) -> str:
        return str(self.value)

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.value!r})"
