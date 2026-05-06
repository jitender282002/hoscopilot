"""Get Organization Membership Use Case."""

from __future__ import annotations

from app.application.org_memberships.dto.response import OrgMembershipResponseDTO
from app.domain.org_memberships.exceptions import OrgMembershipNotFoundError
from app.domain.org_memberships.interfaces import OrgMembershipRepository


class GetOrgMembershipUseCase:
    """Use case for getting a specific organization membership."""

    def __init__(self, repository: OrgMembershipRepository):
        self._repository = repository

    async def execute(self, membership_id: int) -> OrgMembershipResponseDTO:
        """
        Get a specific organization membership by ID.

        Args:
            membership_id: The membership ID

        Returns:
            OrgMembershipResponseDTO

        Raises:
            OrgMembershipNotFoundError: If membership not found
        """
        membership = await self._repository.get_by_id(membership_id)
        if not membership:
            raise OrgMembershipNotFoundError(membership_id)

        return OrgMembershipResponseDTO.model_validate(membership.to_dict())
