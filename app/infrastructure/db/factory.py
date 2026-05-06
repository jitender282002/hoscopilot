"""Database session factory for creating SQLAlchemy async sessions.

This module provides a factory class for creating database sessions with
proper configuration and error handling.
"""
from __future__ import annotations

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.ext.asyncio.engine import AsyncEngine

from app.core.config import Settings


class DBSessionFactory:
    """Factory for creating database sessions.

    This class is designed to work with dependency injection and supports
    future extensions like database sharding and multi-tenancy.
    """

    def __init__(self, settings: Settings):
        """Initialize the session factory with database settings.

        Args:
            settings: Application settings containing database configuration
        """
        self.settings = settings
        self.engine = self._create_engine()
        self.session_factory = self._create_session_factory()

    def _create_engine(self) -> AsyncEngine:
        """Create and configure the async SQLAlchemy engine with optimized settings."""
        from sqlalchemy.ext.asyncio import create_async_engine

        return create_async_engine(
            self.settings.DATABASE_URL,
            echo=self.settings.SQLALCHEMY_ECHO,
            future=True,
            pool_pre_ping=True,  # Enable connection health checks
            pool_size=10,  # Number of connections to keep open
            max_overflow=20,  # Max connections that can be created beyond pool_size
            pool_timeout=30,  # Seconds to wait before giving up on getting a connection
            pool_recycle=3600,  # Recycle connections after 1 hour
        )

    def _create_session_factory(self) -> async_sessionmaker[AsyncSession]:
        """Create a session factory with the configured engine."""
        return async_sessionmaker(
            self.engine,
            expire_on_commit=False,
            autoflush=False,
            class_=AsyncSession,
        )

    async def __call__(self) -> AsyncGenerator[AsyncSession, None]:
        """Create a new database session.

        Yields:
            AsyncSession: A new database session

        Note:
            The session is automatically closed when the context exits.
        """
        async with self.session_factory() as session:
            try:
                yield session
            except Exception as e:
                await session.rollback()
                raise e
            finally:
                await session.close()
