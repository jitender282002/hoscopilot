from __future__ import annotations

from abc import ABC
from typing import Generic, TypeVar, Optional, List, Callable

from sqlalchemy.ext.asyncio import AsyncSession

T = TypeVar("T")

from app.infrastructure.db.unit_of_work import UnitOfWork

class BaseRepository(Generic[T], ABC):
    """
    Generic base repository that uses a Unit of Work
    injected via DI container.
    """

    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    @property
    def session(self) -> AsyncSession:
        """Get the current active session from UnitOfWork."""
        return self.unit_of_work.session

    async def find_all(self, session: AsyncSession, filters: dict) -> List[T]:
        raise NotImplementedError

    async def find_one(self, session: AsyncSession, filters: dict) -> Optional[T]:
        raise NotImplementedError
