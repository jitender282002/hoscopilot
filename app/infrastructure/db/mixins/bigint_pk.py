from __future__ import annotations

from sqlalchemy import BigInteger, Identity
from sqlalchemy.orm import Mapped, mapped_column


class BigIntPKMixin:
    """
    Standard BigInt primary key mixin for auto-incrementing BIGINT IDs.
    Uses modern SQLAlchemy Identity() API for consistent behavior
    across PostgresSQL, MySQL, and SQLite.
    """

    id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True, cycle=False), primary_key=True
    )
