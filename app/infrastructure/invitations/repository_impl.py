from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional, List

from sqlalchemy import select, and_

from app.domain.org_users.entities import Invitation
from app.domain.enums import InvitationStatusEnum
from app.domain.org_users.repository.invitation_interfaces import InvitationRepository
from app.infrastructure.db.models.org_users.invitation import (
    Invitation as InvitationModel,
)
from app.infrastructure.db.unit_of_work import UnitOfWork, get_current_session
from app.infrastructure.invitations.mapper import InvitationMapper


class InvitationRepositoryImpl(InvitationRepository):
    """SQLAlchemy implementation of InvitationRepository."""

    def __init__(self, unit_of_work: UnitOfWork):
        """Initialize repository with unit of work.

        Args:
            unit_of_work: Unit of Work for transaction and event management
        """
        # Store unit_of_work for type compatibility, but use get_current_session() for actual session access
        self.unit_of_work = unit_of_work

    def _get_session(self):
        """Get the current session from context.

        Returns:
            AsyncSession: The current active session

        Raises:
            RuntimeError: If no session is active
        """
        session = get_current_session()
        if session is None:
            raise RuntimeError(
                "Repository method called outside of Unit of Work context. "
                "All repository operations must be performed within a UoW context manager."
            )
        return session

    async def create(
        self,
        email: str,
        role: str,
        organization_id: int,
        permissions: List[str],
        invited_by: Optional[int],
        expires_in_hours: int,
    ) -> Invitation:
        """Create a new invitation."""
        session = self._get_session()
        expires_at = datetime.now(timezone.utc) + timedelta(hours=expires_in_hours)

        invitation = InvitationModel(
            email=email,
            role=role,
            organization_id=organization_id,
            permissions=permissions,
            invited_by=invited_by,
            expires_at=expires_at,
            status="pending",
        )

        session.add(invitation)
        await session.flush()
        return InvitationMapper.to_domain(invitation)

    async def get_by_token(self, token: str) -> Optional[Invitation]:
        """Get invitation by token."""
        session = self._get_session()
        query = select(InvitationModel).where(
            and_(
                InvitationModel.token == token,
                InvitationModel.status == InvitationStatusEnum.PENDING.value,
            )
        )
        result = await session.scalar(query)
        return InvitationMapper.to_domain(result) if result else None

    async def get_by_id(self, invitation_id: int) -> Optional[Invitation]:
        """Get invitation by ID."""
        session = self._get_session()
        query = select(InvitationModel).where(InvitationModel.id == invitation_id)
        result = await session.scalar(query)
        return InvitationMapper.to_domain(result) if result else None

    async def get_by_email_and_org(
        self, email: str, organization_id: int
    ) -> Optional[Invitation]:
        """Get pending invitation by email and organization."""
        session = self._get_session()
        query = select(InvitationModel).where(
            and_(
                InvitationModel.email == email,
                InvitationModel.organization_id == organization_id,
                InvitationModel.status == InvitationStatusEnum.PENDING.value,
            )
        )
        result = await session.scalar(query)
        return InvitationMapper.to_domain(result) if result else None

    async def get_pending_by_organization(
        self, organization_id: int
    ) -> List[Invitation]:
        """Get all pending invitations for an organization."""
        session = self._get_session()
        query = (
            select(InvitationModel)
            .where(
                and_(
                    InvitationModel.organization_id == organization_id,
                    InvitationModel.status == InvitationStatusEnum.PENDING.value,
                )
            )
            .order_by(InvitationModel.created_at.desc())
        )

        result = await session.scalars(query)
        return [InvitationMapper.to_domain(m) for m in result.unique()]

    async def mark_as_accepted(self, token: str) -> Optional[Invitation]:
        """Mark invitation as accepted."""
        session = self._get_session()
        # We need to query the Model to update it
        query = select(InvitationModel).where(
            and_(
                InvitationModel.token == token,
                InvitationModel.status == InvitationStatusEnum.PENDING.value,
            )
        )
        invitation = await session.scalar(query)
        if invitation:
            invitation.status = "accepted"
            invitation.accepted_at = datetime.now(timezone.utc)
            await session.flush()
            return InvitationMapper.to_domain(invitation)
        return None

    async def mark_as_expired(self) -> List[Invitation]:
        """Mark expired invitations as expired."""
        session = self._get_session()
        query = select(InvitationModel).where(
            and_(
                InvitationModel.status == InvitationStatusEnum.PENDING.value,
                InvitationModel.expires_at < datetime.now(timezone.utc),
            )
        )

        result = await session.scalars(query)
        expired_invitations = list(result)

        for invitation in expired_invitations:
            invitation.status = "expired"

        await session.flush()
        return [InvitationMapper.to_domain(m) for m in expired_invitations]

    async def delete(self, invitation_id: int) -> bool:
        """Delete an invitation."""
        session = self._get_session()
        query = select(InvitationModel).where(InvitationModel.id == invitation_id)
        invitation = await session.scalar(query)

        if invitation:
            await session.delete(invitation)
            await session.flush()
            return True
        return False

    async def revoke(self, token: str) -> Optional[Invitation]:
        """Revoke an invitation."""
        session = self._get_session()
        query = select(InvitationModel).where(
            and_(
                InvitationModel.token == token,
                InvitationModel.status == InvitationStatusEnum.PENDING.value,
            )
        )
        invitation = await session.scalar(query)
        if invitation:
            invitation.status = "revoked"
            await session.flush()
            return InvitationMapper.to_domain(invitation)
        return None

    async def update(self, invitation_id: int, token: str) -> Optional[Invitation]:
        """Update an invitation."""
        session = self._get_session()
        query = select(InvitationModel).where(InvitationModel.id == invitation_id)
        invitation = await session.scalar(query)

        if invitation:
            invitation.token = token
            await session.flush()
            return InvitationMapper.to_domain(invitation)
        return None

    async def reinvite(
        self, invitation_id: int, new_token: str, expires_in_hours: int
    ) -> Optional[Invitation]:
        """Re-invite an existing invitation with new token and expiration."""
        session = self._get_session()
        query = select(InvitationModel).where(InvitationModel.id == invitation_id)
        invitation = await session.scalar(query)

        if invitation:
            invitation.token = new_token
            invitation.status = "pending"
            invitation.expires_at = datetime.now(timezone.utc) + timedelta(
                hours=expires_in_hours
            )
            await session.flush()
            return InvitationMapper.to_domain(invitation)
        return None
