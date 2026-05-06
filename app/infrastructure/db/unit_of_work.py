"""Unit of Work pattern implementation for database transaction management.

This module provides a Unit of Work implementation that manages database sessions
and transactions, with support for event publishing and error handling.
"""
from __future__ import annotations

import logging
from contextvars import ContextVar
from types import TracebackType
from typing import Any, List, Optional, Type, TypeVar

from sqlalchemy.exc import (
    DatabaseError as SQLAlchemyError,
    IntegrityError,
    OperationalError,
)
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.domain.shared.interfaces import UnitOfWorkInterface
from app.infrastructure.db.exceptions import (
    DatabaseError,
    DatabaseUnavailableError,
    DatabaseIntegrityError,
)
from app.infrastructure.events.event_publisher import EventPublisher

logger = logging.getLogger(__name__)

# Type variable for the UnitOfWork class
UOW = TypeVar("UOW", bound="UnitOfWork")

# Context variable for the current session
_current_session: ContextVar[Optional[AsyncSession]] = ContextVar(
    "current_db_session", default=None
)


class UnitOfWork(UnitOfWorkInterface):
    """Unit of Work pattern implementation for managing database transactions.

    This class provides a context manager for database transactions with automatic
    commit/rollback behavior and event publishing.
    """

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        event_publisher: Optional[EventPublisher] = None,
    ) -> None:
        """Initialize the Unit of Work.

        Args:
            session_factory: Factory for creating database sessions
            event_publisher: Optional event publisher for domain events
        """
        self._session_factory = session_factory
        self._publisher = event_publisher
        self._session: Optional[AsyncSession] = None
        self._events: List[Any] = []
        self._is_committed: bool = False

    async def __aenter__(self: UOW) -> UOW:
        """Enter the async context manager.

        Returns:
            The UnitOfWork instance
        """
        if self._session is not None:
            raise RuntimeError("Session already initialized")

        self._session = self._session_factory()
        _current_session.set(self._session)
        self._is_committed = False
        return self

    async def __aexit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc_val: Optional[BaseException],
        exc_tb: Optional[TracebackType],
    ) -> None:
        """Exit the async context manager, handling commit/rollback as needed."""
        if self._session is None:
            return

        try:
            if exc_type is not None:
                # Exception occurred, rollback
                await self._safe_rollback()
            elif not self._is_committed:
                # No exception but commit not called explicitly
                await self.commit()
        except Exception as e:
            logger.exception("Error during transaction cleanup: %s", str(e))
            await self._safe_rollback()
            raise
        finally:
            await self._close_session()
            _current_session.set(None)

    async def commit(self) -> None:
        """Commit the current transaction.

        Raises:
            DatabaseError: If there's an error during commit
            DatabaseIntegrityError: If there's an integrity constraint violation
            DatabaseUnavailableError: If the database is unavailable
        """
        if self._session is None:
            raise RuntimeError("No active session")

        if self._is_committed:
            raise RuntimeError("Transaction already committed")

        try:
            # Flush any pending changes
            await self._session.flush()

            # Publish events BEFORE commit (within the same transaction)
            # This ensures audit logs and other event-driven side effects
            # are persisted atomically with the main changes
            await self.publish_events()

            # Commit the transaction (includes both main changes and event side effects)
            await self._session.commit()
            self._is_committed = True

        except IntegrityError as e:
            await self._safe_rollback()
            logger.error("Integrity error during commit: %s", str(e))
            raise DatabaseIntegrityError("Database integrity error") from e

        except OperationalError as e:
            await self._safe_rollback()
            logger.error("Operational error during commit: %s", str(e))
            raise DatabaseUnavailableError("Database unavailable") from e

        except SQLAlchemyError as e:
            await self._safe_rollback()
            logger.error("Database error during commit: %s", str(e))
            raise DatabaseError("Database error") from e

        except Exception as e:
            await self._safe_rollback()
            logger.exception("Unexpected error during commit")
            raise DatabaseError("Unexpected database error") from e

    async def commit_audit_events(self) -> None:
        """Commit only audit events independently of the main transaction.

        This method creates a separate transaction to persist audit events,
        ensuring they are saved even when the main transaction fails.
        This is critical for security events like failed login attempts.
        """
        if not self._events or not self._publisher:
            logger.warning(
                f"Skipping audit event commit: events={len(self._events)}, publisher={self._publisher is not None}"
            )
            return

        # Create a separate session for audit events to ensure they persist
        audit_session = self._session_factory()
        try:
            # Publish audit events in a separate transaction
            for event in self._events:
                logger.debug(f"Publishing audit event: {event.__class__.__name__}")
                await self._publisher.publish(event, audit_session)

            # Commit audit events immediately
            await audit_session.commit()
            logger.info(f"Committed {len(self._events)} audit events independently")

            # Remove committed events from the main transaction
            self._events.clear()

        except Exception as e:
            logger.error(
                "Failed to commit audit events independently: %s", str(e), exc_info=True
            )
            await audit_session.rollback()
            # Don't re-raise - we don't want audit failures to break the main flow
        finally:
            await audit_session.close()

    async def publish_events(self) -> None:
        """Publish all collected domain events.

        Note: This method is called BEFORE the transaction commits, so any
        exceptions raised here will cause the entire transaction to rollback.
        """
        logger.debug(
            f"Publishing events: {len(self._events)} events collected, publisher={self._publisher is not None}, session={self._session is not None}"
        )

        if not self._events or not self._publisher or not self._session:
            logger.warning(
                f"Skipping event publishing: events={len(self._events)}, publisher={self._publisher is not None}, session={self._session is not None}"
            )
            return

        # Publish events and allow exceptions to propagate
        # This ensures that if event publishing fails, the transaction rolls back
        for event in self._events:
            logger.debug(f"Publishing event: {event.__class__.__name__}")
            await self._publisher.publish(event, self._session)

        # Clear events only after successful publishing
        self._events.clear()

    def collect(self, events: List[Any]) -> None:
        """Collect domain events to be published after commit.

        Args:
            events: List of domain events to collect
        """
        if self._is_committed:
            raise RuntimeError("Cannot collect events after commit")
        logger.debug(
            f"Collecting {len(events)} events: {[e.__class__.__name__ for e in events]}"
        )
        self._events.extend(events)

    @property
    def session(self) -> AsyncSession:
        """Get the current database session.

        Returns:
            The current AsyncSession instance

        Raises:
            RuntimeError: If no session is active
        """
        if self._session is None:
            raise RuntimeError("No active session")
        return self._session

    async def _safe_rollback(self) -> None:
        """Safely rollback the current transaction if it exists."""
        if self._session is not None:
            try:
                await self._session.rollback()
            except Exception as e:
                logger.error("Error during rollback: %s", str(e), exc_info=True)

    async def _close_session(self) -> None:
        """Safely close the current session if it exists."""
        if self._session is not None:
            try:
                await self._session.close()
            except Exception as e:
                logger.error("Error closing session: %s", str(e), exc_info=True)
            finally:
                self._session = None


def get_current_session() -> Optional[AsyncSession]:
    """Get the current database session from the context.

    Returns:
        The current AsyncSession if one exists, None otherwise
    """
    return _current_session.get()
