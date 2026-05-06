from __future__ import annotations

from typing import TypeVar, Sequence

from sqlalchemy.orm import Mapped, relationship

T = TypeVar("T")


class RelationshipMixin:
    """
    Standardized relationship helpers with proper SQLAlchemy 2.0 typing.
    """

    @staticmethod
    def many_to_one(
        target: type[T],
        foreign_keys: Sequence,
        back_populates: str | None = None,
        **kwargs,
    ) -> Mapped[T]:
        return relationship(
            target,
            foreign_keys=foreign_keys,
            back_populates=back_populates,
            **kwargs,
        )

    @staticmethod
    def one_to_many(
        target: type[T],
        back_populates: str,
        cascade: str = "all, delete-orphan",
        **kwargs,
    ) -> Mapped[list[T]]:
        return relationship(
            target,
            back_populates=back_populates,
            cascade=cascade,
            **kwargs,
        )
