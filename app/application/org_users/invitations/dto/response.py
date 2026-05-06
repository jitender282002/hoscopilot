"""Response DTOs for Invitation API."""

from datetime import datetime
from typing import List, Optional, Dict, Any, Generic, TypeVar

from pydantic import BaseModel, Field, EmailStr

T = TypeVar("T")


class InvitationResponseDTO(BaseModel):
    """Base DTO for invitation responses."""

    id: int = Field(..., description="Unique invitation ID")
    email: EmailStr = Field(..., description="Email address of the invitee")
    invitation_type: str = Field(..., description="Type of invitation")
    status: str = Field(..., description="Invitation status")
    organization_id: int = Field(..., description="Organization ID")
    organization_name: Optional[str] = Field(None, description="Organization name")
    role_id: Optional[int] = Field(None, description="Role ID")
    role_name: Optional[str] = Field(None, description="Role name")
    team_id: Optional[int] = Field(None, description="Team ID")
    team_name: Optional[str] = Field(None, description="Team name")
    project_id: Optional[int] = Field(None, description="Project ID")
    project_name: Optional[str] = Field(None, description="Project name")
    permissions: List[str] = Field(
        default_factory=list, description="Permissions granted"
    )
    message: Optional[str] = Field(None, description="Personal message to invitee")
    invitation_token: Optional[str] = Field(None, description="Invitation token")
    expires_at: Optional[datetime] = Field(None, description="Invitation expiration")
    accepted_at: Optional[datetime] = Field(
        None, description="When the invitation was accepted"
    )
    rejected_at: Optional[datetime] = Field(
        None, description="When the invitation was rejected"
    )
    cancelled_at: Optional[datetime] = Field(
        None, description="When the invitation was cancelled"
    )
    invited_by: int = Field(..., description="ID of the user who sent the invitation")
    invited_by_name: Optional[str] = Field(
        None, description="Name of the user who sent the invitation"
    )
    accepted_by: Optional[int] = Field(
        None, description="ID of the user who accepted the invitation"
    )
    accepted_by_name: Optional[str] = Field(
        None, description="Name of the user who accepted the invitation"
    )
    rejected_by: Optional[int] = Field(
        None, description="ID of the user who rejected the invitation"
    )
    rejected_by_name: Optional[str] = Field(
        None, description="Name of the user who rejected the invitation"
    )
    cancelled_by: Optional[int] = Field(
        None, description="ID of the user who cancelled the invitation"
    )
    cancelled_by_name: Optional[str] = Field(
        None, description="Name of the user who cancelled the invitation"
    )
    resend_count: int = Field(
        ..., description="Number of times the invitation was resent"
    )
    last_sent_at: Optional[datetime] = Field(
        None, description="When the invitation was last sent"
    )
    created_at: datetime = Field(..., description="When the invitation was created")
    updated_at: datetime = Field(
        ..., description="When the invitation was last updated"
    )
    custom_fields: Dict[str, Any] = Field(
        default_factory=dict, description="Custom invitation fields"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional invitation metadata"
    )


class PaginationMetadataDTO(BaseModel):
    """Pagination metadata for list responses."""

    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")


class InvitationListResponseDTO(BaseModel, Generic[T]):
    """DTO for paginated list of invitations."""

    items: List[T] = Field(..., description="List of invitations")
    pagination: PaginationMetadataDTO = Field(..., description="Pagination metadata")


class CreateInvitationResponseDTO(BaseModel):
    """Response DTO for creating an invitation."""

    id: int = Field(..., description="The ID of the created invitation")
    status: str = Field(..., description="Creation status")
    message: str = Field(..., description="Status message")
    invitation_token: Optional[str] = Field(None, description="Invitation token")
    created_at: datetime = Field(..., description="When the invitation was created")


class UpdateInvitationResponseDTO(BaseModel):
    """Response DTO for updating an invitation."""

    id: int = Field(..., description="The ID of the updated invitation")
    status: str = Field(..., description="Update status")
    message: str = Field(..., description="Status message")
    updated_at: datetime = Field(..., description="When the invitation was updated")


class DeleteInvitationResponseDTO(BaseModel):
    """Response DTO for deleting an invitation."""

    id: int = Field(..., description="The ID of the deleted invitation")
    status: str = Field(..., description="Deletion status")
    message: str = Field(..., description="Status message")
    deleted_at: datetime = Field(..., description="When the invitation was deleted")


class AcceptInvitationResponseDTO(BaseModel):
    """Response DTO for accepting an invitation."""

    invitation_id: int = Field(..., description="Invitation ID")
    user_id: Optional[int] = Field(None, description="User ID")
    status: str = Field(..., description="Acceptance status")
    message: str = Field(..., description="Status message")
    accepted_at: datetime = Field(..., description="When the invitation was accepted")
    role_assigned: Optional[str] = Field(None, description="Role that was assigned")


class RejectInvitationResponseDTO(BaseModel):
    """Response DTO for rejecting an invitation."""

    invitation_id: int = Field(..., description="Invitation ID")
    status: str = Field(..., description="Rejection status")
    message: str = Field(..., description="Status message")
    rejected_at: datetime = Field(..., description="When the invitation was rejected")


class ResendInvitationResponseDTO(BaseModel):
    """Response DTO for resending an invitation."""

    invitation_id: int = Field(..., description="Invitation ID")
    status: str = Field(..., description="Resend status")
    message: str = Field(..., description="Status message")
    resent_at: datetime = Field(..., description="When the invitation was resent")
    resend_count: int = Field(..., description="New resend count")
    new_expires_at: Optional[datetime] = Field(None, description="New expiration date")


class CancelInvitationResponseDTO(BaseModel):
    """Response DTO for canceling an invitation."""

    invitation_id: int = Field(..., description="Invitation ID")
    status: str = Field(..., description="Cancel status")
    message: str = Field(..., description="Status message")
    cancelled_at: datetime = Field(..., description="When the invitation was cancelled")
    cancelled_by: int = Field(
        ..., description="ID of the user who cancelled the invitation"
    )


class InvitationStatsResponseDTO(BaseModel):
    """DTO for invitation statistics."""

    total_invitations: int = Field(..., description="Total number of invitations")
    invitations_by_type: Dict[str, int] = Field(
        ..., description="Count of invitations by type"
    )
    invitations_by_status: Dict[str, int] = Field(
        ..., description="Count of invitations by status"
    )
    pending_invitations: int = Field(..., description="Number of pending invitations")
    accepted_invitations: int = Field(..., description="Number of accepted invitations")
    rejected_invitations: int = Field(..., description="Number of rejected invitations")
    expired_invitations: int = Field(..., description="Number of expired invitations")
    acceptance_rate: float = Field(..., description="Acceptance rate percentage")
    avg_acceptance_time_hours: Optional[float] = Field(
        None, description="Average acceptance time in hours"
    )
    invitations_last_24h: int = Field(
        ..., description="Number of invitations in the last 24 hours"
    )
    invitations_timeline: Dict[str, int] = Field(
        ..., description="Invitation creation timeline"
    )
    last_updated: datetime = Field(
        ..., description="When the statistics were last updated"
    )
