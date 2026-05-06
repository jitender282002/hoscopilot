from __future__ import annotations

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

convention = {
    "ix": "ix_%(table_name)s_%(column_0_name)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

metadata = MetaData(naming_convention=convention)


class Base(DeclarativeBase):
    metadata = metadata

    def __repr__(self) -> str:
        cols = getattr(self.__class__, "__table__", None)
        if cols is None:
            return f"<{self.__class__.__name__}>"
        # pick first 3 columns for compact repr
        keys = [c.name for c in self.__table__.columns][:3]
        kv = " ".join(f"{k}={getattr(self, k, None)!r}" for k in keys)
        return f"<{self.__class__.__name__} {kv}>"
