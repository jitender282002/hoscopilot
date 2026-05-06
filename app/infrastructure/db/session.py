"""Database session management and FastAPI dependencies.

This module provides database session management and FastAPI dependencies
for handling database sessions with proper transaction management.
"""
from __future__ import annotations

import logging
from typing import AsyncGenerator

from fastapi import Depends
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.db.exceptions import (
    DatabaseError,
    DatabaseIntegrityError,
    DatabaseUnavailableError,
)
from app.infrastructure.db.factory import DBSessionFactory

logger = logging.getLogger(__name__)


async def get_db_session(
    factory: DBSessionFactory = Depends(),
) -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for getting a database session with transaction management.
    
    This dependency provides a database session that's automatically committed on success
    or rolled back on error. The session is automatically closed when the request is complete.
    
    Args:
        factory: Injected DBSessionFactory instance
        
    Yields:
        AsyncSession: A database session
        
    Raises:
        DatabaseError: For general database errors
        DatabaseIntegrityError: For integrity constraint violations
        DatabaseUnavailableError: If database is unreachable
    """
    session: AsyncSession | None = None
    try:
        # Get a new session from the factory
        session = await factory()
        yield session
        await session.commit()
    except IntegrityError as e:
        if session:
            await session.rollback()
        logger.exception("Database integrity error")
        raise DatabaseIntegrityError("Database integrity error") from e
    except OperationalError as e:
        if session:
            await session.rollback()
        logger.exception("Database operational error")
        raise DatabaseUnavailableError("Database unavailable") from e
    except SQLAlchemyError as e:
        if session:
            await session.rollback()
        logger.exception("Database error")
        raise DatabaseError("Database error occurred") from e
    except Exception:  # noqa
        if session:
            await session.rollback()
        logger.exception("Unexpected DB failure")
        raise
    finally:
        if session:
            await session.close()
