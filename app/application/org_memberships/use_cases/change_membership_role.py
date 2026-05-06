"""Change Membership Role Use Case."""

from __future__ import annotations

from app.application.org_memberships.dto.response import (
    OrgMembershipResponseDTO,
    ChangeMembershipRoleDTO,
)
from app.domain.org_memberships.exceptions import (
    OrgMembershipNotFoundError,
    InvalidRoleChangeError,
)
from app.domain.org_memberships.interfaces import OrgMembershipRepository


class ChangeMembershipRoleUseCase:
    """Use case for changing a membership role."""

    def __init__(self, repository: OrgMembershipRepository):
        self._repository = repository

    async def execute(
        self,
        membership_id: int,
        dto: ChangeMembershipRoleDTO
    ) -> OrgMembershipResponseDTO:
        """
        Change the role of an organization membership.

        Args:
            membership_id: The membership ID
            dto: Change role request DTO

        Returns:
            OrgMembershipResponseDTO

        Raises:
            OrgMembershipNotFoundError: If membership not found
            InvalidRoleChangeError: If role change is invalid
        """
        # Get existing membership
        membership = await self._repository.get_by_id(membership_id)
        if not membership:
            raise OrgMembershipNotFoundError(membership_id)

        # Validate role change
        if dto.new_role == membership.role:
            raise InvalidRoleChangeError(membership.role.value, dto.new_role.value)

        # Change role
        membership.change_role(dto.new_role)

        # Save updated membership
        updated_membership = await self._repository.update(membership)

        return OrgMembershipResponseDTO.model_validate(updated_membership.to_dict())
