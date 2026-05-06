"""Base Enum Module

This module defines the BaseEnum class that serves as the foundation for all enums in the application.
It provides common functionality like value validation, name/value retrieval, and type safety.

When to use:
- When creating new enums that need consistent behavior
- For type-safe string enums with validation
- When you need to convert between string values and enum members

Example:
    class Status(BaseEnum):
        ACTIVE = "active"
        INACTIVE = "inactive"

    # Convert string to enum
    status = Status.from_string("active")  # Returns Status.ACTIVE
"""
from __future__ import annotations

from enum import StrEnum
from typing import TypeVar, Type, List

T = TypeVar("T", bound="BaseEnum")


class BaseEnum(StrEnum):
    """Base class for all domain enums in the application.

    Provides common functionality for all enums including:
    - String representation
    - Value validation
    - Type safety
    - Default value handling
    - Conversion utilities

    All domain enums should inherit from this class to maintain consistency
    across the codebase.
    """

    @classmethod
    def values(cls) -> List[str]:
        """Get all possible values of this enum.

        Returns:
            List[str]: A list of all enum values as strings

        Example:
            Status.values()  # Returns ["active", "inactive"]
        """
        return [e.value for e in cls]  # type: ignore

    @classmethod
    def names(cls) -> List[str]:
        """Get all possible names of this enum.

        Returns:
            List[str]: A list of all enum member names

        Example:
            Status.names()  # Returns ["ACTIVE", "INACTIVE"]
        """
        return [e.name for e in cls]  # type: ignore

    @classmethod
    def from_string(cls: Type[T], value: str) -> T:
        """Safely convert a string to the corresponding enum member.

        This is the preferred way to convert strings to enum values as it provides
        clear error messages for invalid values.

        Args:
            value: The string value to convert

        Returns:
            The corresponding enum member

        Raises:
            ValueError: If the string doesn't match any enum value

        Example:
            status = Status.from_string("active")  # Returns Status.ACTIVE
        """
        try:
            return cls(value)  # type: ignore
        except ValueError:
            valid_values = ", ".join(f"'{v}'" for v in cls.values())
            raise ValueError(
                f"'{value}' is not a valid {cls.__name__}. "
                f"Must be one of: {valid_values}"
            ) from None

    @classmethod
    def get_enum(cls: Type[T], value: str) -> T:
        """Alias for from_string for backward compatibility.

        Prefer using from_string() in new code.
        """
        return cls.from_string(value)

    @classmethod
    def default(cls: Type[T]) -> T:
        """Get the default value for this enum.

        This method should be overridden by subclasses to provide a sensible default.
        The default implementation returns the first defined enum value.

        Returns:
            The default enum member

        Raises:
            ValueError: If the enum has no values defined

        Example:
            class Status(BaseEnum):
                ACTIVE = "active"
                INACTIVE = "inactive"

                @classmethod
                def default(cls) -> 'Status':
                    return cls.ACTIVE
        """
        try:
            return next(iter(cls))  # type: ignore
        except StopIteration:
            raise ValueError(f"Cannot get default value for empty enum {cls.__name__}")
        return next(iter(cls))  # type: ignore
