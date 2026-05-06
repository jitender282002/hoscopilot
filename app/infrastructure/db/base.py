from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase


class Base(AsyncAttrs, DeclarativeBase):
    """
    Base class for all SQLAlchemy models with async support.
    - Allows async lazy-loading
    - Compatible with SQLAlchemy 2.0 style ORM
    - Works with Alembic autogenerate
    """

    pass
