"""Organization Memberships Response DTOs."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel

from app.domain.org_memberships.entities import MembershipRole, MembershipStatus


class OrgMembershipResponseDTO(BaseModel):
    """Organization membership response DTO."""
    id: int
    org_user_id: int
    organization_id: int
    role: MembershipRole
    status: MembershipStatus
    joined_at: datetime
    created_at: datetime
    updated_at: datetime


class OrgMembershipListResponseDTO(BaseModel):
    """Organization membership list response DTO."""
    memberships: List[OrgMembershipResponseDTO]
    total: int
    page: int
    limit: int


class CreateOrgMembershipDTO(BaseModel):
    """Create organization membership request DTO."""
    org_user_id: int
    organization_id: int
    role: MembershipRole
    status: MembershipStatus = MembershipStatus.ACTIVE


class UpdateOrgMembershipDTO(BaseModel):
    """Update organization membership request DTO."""
    role: Optional[MembershipRole] = None
    status: Optional[MembershipStatus] = None


class ChangeMembershipRoleDTO(BaseModel):
    """Change membership role request DTO."""
    new_role: MembershipRole


class OrgMembershipStatsDTO(BaseModel):
    """Organization membership statistics DTO."""
    total_memberships: int
    active_memberships: int
    inactive_memberships: int
    suspended_memberships: int
    pending_memberships: int


class MembershipRoleDTO(BaseModel):
    """Membership role DTO."""
    value: str
    description: str


class MembershipStatusDTO(BaseModel):
    """Membership status DTO."""
    value: str
    description: str
