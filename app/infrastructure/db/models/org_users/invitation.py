from __future__ import annotations

from datetime import datetime
from typing import Optional, TYPE_CHECKING

from sqlalchemy import String, DateTime, ForeignKey, Index, BigInteger, DefaultClause
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.infrastructure.db.mixins import BigIntPKMixin, TimestampMixin
from app.infrastructure.db.models.base import Base

if TYPE_CHECKING:
    from app.infrastructure.db.models import OrganizationModel, OrgUserModel


class Invitation(Base, BigIntPKMixin, TimestampMixin):
    """OrganizationModel invitation for an email address and role."""

    __tablename__ = "invitations"
    __table_args__ = (Index("ix_invitations_org_email", "organization_id", "email"),)

    organization_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    role: Mapped[str] = mapped_column(String(64), nullable=False)
    permissions: Mapped[Optional[list[str]]] = mapped_column(
        ARRAY(String), nullable=True, default=list
    )
    token: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        server_default=DefaultClause("gen_random_uuid()"),
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    accepted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    invited_by: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("org_users.id", ondelete="SET NULL"), nullable=True
    )

    invited_by_user: Mapped[Optional["OrgUserModel"]] = relationship(
        "OrgUserModel", lazy="joined"
    )
    organization: Mapped["OrganizationModel"] = relationship(
        "OrganizationModel", lazy="joined"
    )
