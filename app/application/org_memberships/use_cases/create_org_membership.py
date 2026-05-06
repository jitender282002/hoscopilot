"""Create Organization Membership Use Case."""

from __future__ import annotations

from app.application.org_memberships.dto.response import (
    OrgMembershipResponseDTO,
    CreateOrgMembershipDTO,
)
from app.domain.org_memberships.entities import (
    OrganizationMembership,
    OrgUserId,
    OrganizationId,
)
from app.domain.org_memberships.exceptions import (
    OrgMembershipAlreadyExistsError,
    InvalidOrgMembershipError,
)
from app.domain.org_memberships.interfaces import OrgMembershipRepository


class CreateOrgMembershipUseCase:
    """Use case for creating a new organization membership."""

    def __init__(self, repository: OrgMembershipRepository):
        self._repository = repository

    async def execute(self, dto: CreateOrgMembershipDTO) -> OrgMembershipResponseDTO:
        """
        Create a new organization membership.

        Args:
            dto: Create organization membership request DTO

        Returns:
            OrgMembershipResponseDTO

        Raises:
            OrgMembershipAlreadyExistsError: If membership already exists
            InvalidOrgMembershipError: If membership data is invalid
        """
        # Validate membership uniqueness
        if await self._repository.exists_by_org_user_and_org(dto.org_user_id, dto.organization_id):
            raise OrgMembershipAlreadyExistsError(dto.org_user_id, dto.organization_id)

        # Validate org user exists
        if not await self._repository.validate_org_user_exists(dto.org_user_id):
            raise InvalidOrgMembershipError(f"Org user {dto.org_user_id} does not exist")

        # Validate organization exists
        if not await self._repository.validate_organization_exists(dto.organization_id):
            raise InvalidOrgMembershipError(f"Organization {dto.organization_id} does not exist")

        # Create domain entity
        membership = OrganizationMembership(
            org_user_id=OrgUserId(dto.org_user_id),
            organization_id=OrganizationId(dto.organization_id),
            role=dto.role,
            status=dto.status,
        )

        # Save membership
        created_membership = await self._repository.create(membership)

        return OrgMembershipResponseDTO.model_validate(created_membership.to_dict())
