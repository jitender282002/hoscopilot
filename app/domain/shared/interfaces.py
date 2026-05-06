from abc import ABC, abstractmethod
from types import TracebackType
from typing import Any, List, Optional, Type, TypeVar

UOW = TypeVar("UOW", bound="UnitOfWorkInterface")

class UnitOfWorkInterface(ABC):
    """Interface for Unit of Work pattern."""

    @abstractmethod
    async def __aenter__(self: UOW) -> UOW:
        """Enter the async context manager."""
        pass

    @abstractmethod
    async def __aexit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc_val: Optional[BaseException],
        exc_tb: Optional[TracebackType],
    ) -> None:
        """Exit the async context manager."""
        pass

    @abstractmethod
    async def commit(self) -> None:
        """Commit the current transaction."""
        pass

    @abstractmethod
    def collect(self, events: List[Any]) -> None:
        """Collect domain events."""
        pass

    @abstractmethod
    async def commit_audit_events(self) -> None:
        """Commit only audit events independently."""
        pass
