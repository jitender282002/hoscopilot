"""List Organization Memberships Use Case."""

from __future__ import annotations

from typing import Optional

from app.application.org_memberships.dto.response import (
    OrgMembershipListResponseDTO,
    OrgMembershipResponseDTO,
)
from app.domain.org_memberships.entities import MembershipRole, MembershipStatus
from app.domain.org_memberships.interfaces import OrgMembershipRepository


class ListOrgMembershipsUseCase:
    """Use case for listing organization memberships with pagination and filtering."""

    def __init__(self, repository: OrgMembershipRepository):
        self._repository = repository

    async def execute(
        self,
        page: int = 1,
        limit: int = 20,
        organization_id: Optional[int] = None,
        role: Optional[MembershipRole] = None,
        status: Optional[MembershipStatus] = None,
    ) -> OrgMembershipListResponseDTO:
        """
        List organization memberships with pagination and filtering.

        Args:
            page: Page number (default: 1)
            limit: Items per page (default: 20)
            organization_id: Filter by organization ID
            role: Filter by membership role
            status: Filter by membership status

        Returns:
            OrgMembershipListResponseDTO with memberships and pagination info
        """
        memberships, total = await self._repository.list_all(
            page=page,
            limit=limit,
            organization_id=organization_id,
            role=role,
            status=status
        )

        membership_dtos = [
            OrgMembershipResponseDTO.model_validate(membership.to_dict())
            for membership in memberships
        ]

        return OrgMembershipListResponseDTO(
            memberships=membership_dtos,
            total=total,
            page=page,
            limit=limit
        )
