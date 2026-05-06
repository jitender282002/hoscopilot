"""Database engine module.

This module provides a singleton database engine instance for the application.
"""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.config import Settings
from app.infrastructure.db.factory import DBSessionFactory

# Global engine instance
_engine: AsyncEngine | None = None


def get_engine() -> AsyncEngine:
    """Get the database engine instance.

    Returns:
        AsyncEngine: The database engine instance

    Raises:
        RuntimeError: If engine is not initialized
    """
    global _engine
    if _engine is None:
        settings = Settings()
        factory = DBSessionFactory(settings)
        _engine = factory.engine
    return _engine


def initialize_engine() -> AsyncEngine:
    """Initialize the database engine.

    Returns:
        AsyncEngine: The initialized database engine
    """
    global _engine
    if _engine is not None:
        return _engine

    settings = Settings()
    factory = DBSessionFactory(settings)
    _engine = factory.engine
    return _engine


# Export the engine for backward compatibility
engine = get_engine()
