"""Database module for the application.

This package provides database-related functionality including session management,
models, and database operations.
"""
import sys
from typing import TYPE_CHECKING, Any, TypeVar

# Import base models and types that don't have dependencies
from .base import Base

# Type hints for static type checkers
if TYPE_CHECKING or 'pytest' in sys.modules:
    from .factory import DBSessionFactory
    from .session import get_db_session
    from .unit_of_work import UnitOfWork

# Re-export non-lazy imports
__all__ = [
    'Base',
    'DBSessionFactory',  # Will be lazy-loaded
    'get_db_session',  # Will be lazy-loaded
    'engine',  # Will be lazy-loaded
    'UnitOfWork',  # Will be lazy-loaded
]

# Lazy loading implementation
_T = TypeVar('_T')


def _lazy_import(name: str) -> Any:
    if name == 'DBSessionFactory':
        from .factory import DBSessionFactory
        return DBSessionFactory
    elif name == 'get_db_session':
        from .session import get_db_session
        return get_db_session
    elif name == 'engine':
        from .engine import engine
        return engine
    elif name == 'UnitOfWork':
        from .unit_of_work import UnitOfWork
        return UnitOfWork
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __getattr__(name: str) -> Any:
    """Lazy load attributes to break circular imports."""
    return _lazy_import(name)


# For mypy type checking
def __dir__() -> list[str]:
    return __all__
