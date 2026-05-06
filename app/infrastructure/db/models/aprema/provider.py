"""Aprima provider table – used to resolve provideruid to display name in analytics."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Text, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.models.base import Base


class AprimaProviderModel(Base):
    """Maps to table aprima_provider. Used to show provider names instead of UIDs in KPIs, unbilled, provider performance."""

    __tablename__ = "aprima_provider"
    __table_args__ = (
        Index("ix_aprima_provider_uid", "provideruid"),
        {"extend_existing": True},
    )

    provideruid: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    fullname: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # Common alternatives in Aprima DBs: displayname, title, firstname, lastname – add if your schema differs
