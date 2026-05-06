"""Service Site model for Aprima analytics."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import BigInteger, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.db.models.base import Base


class ServiceSiteAcuronModel(Base):
    """Service Site table model for Aprima analytics.
    
    Maps to actual table: aprima_list_service_site. Column names match DB.
    Legacy names (service_site_name, address_1) were from service_site_accuron; DB has name, address.
    """

    __tablename__ = "aprima_list_service_site"
    __table_args__ = ({"extend_existing": True},)

    servicesiteuid: Mapped[Optional[str]] = mapped_column(Text, nullable=True, primary_key=True)
    externalid: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    phone1: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    phone2: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    primarycontact: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    financialcenteruid: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    servicesitetypeuid: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    inactive: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    lastmodifieddate: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
