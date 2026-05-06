"""Organization Memberships Infrastructure Mappers."""

from __future__ import annotations

from app.domain.org_memberships.entities import (
    OrganizationMembership,
    OrgUserId,
    OrganizationId,
    MembershipRole,
    MembershipStatus,
)
from app.infrastructure.db.models.org_membership import OrgMembershipModel


class OrgMembershipMapper:
    """Mapper between domain entity and database model."""

    @staticmethod
    def to_domain(model: OrgMembershipModel) -> OrganizationMembership:
        """Convert database model to domain entity."""
        # Map role string to enum
        try:
            role = MembershipRole(model.role)
        except ValueError:
            role = MembershipRole.MEMBER  # Default

        # Map is_active to status
        status = MembershipStatus.ACTIVE if model.is_active else MembershipStatus.INACTIVE

        # Use accepted_at as joined_at, fallback to created_at
        joined_at = model.accepted_at or model.created_at

        return OrganizationMembership(
            org_user_id=OrgUserId(model.org_user_id),
            organization_id=OrganizationId(model.organization_id),
            role=role,
            status=status,
            joined_at=joined_at,
            id=model.id,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def to_model(entity: OrganizationMembership) -> OrgMembershipModel:
        """Convert domain entity to database model."""
        # Map status to is_active boolean
        is_active = entity.status == MembershipStatus.ACTIVE

        # Set accepted_at based on joined_at for active memberships
        accepted_at = entity.joined_at if entity.status == MembershipStatus.ACTIVE else None

        return OrgMembershipModel(
            organization_id=entity.organization_id,
            org_user_id=entity.org_user_id,
            role=entity.role.value,
            is_active=is_active,
            accepted_at=accepted_at,
            # Set default values for other fields
            permissions=None,
            invited_by=None,
            invited_at=None,
        )
