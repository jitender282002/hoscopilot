from __future__ import annotations

from typing import Optional, List

from pydantic import BaseModel, Field


class InvitationResponseDTO(BaseModel):
    """DTO for invitation response."""

    id: int = Field(..., description="Invitation ID")
    email: str = Field(..., description="Invited email address")
    role: str = Field(..., description="Assigned role")
    permissions: List[str] = Field(
        default_factory=list, description="Assigned permissions"
    )
    status: str = Field(
        ..., description="Invitation status (pending, accepted, expired)"
    )
    created_at: str = Field(..., description="Creation timestamp")
    expires_at: Optional[str] = Field(None, description="Expiration timestamp")
    accepted_at: Optional[str] = Field(None, description="Acceptance timestamp")
    invited_by: Optional[str] = Field(None, description="Who sent the invitation")
    organization_id: int = Field(..., description="Organization ID")
    organization_name: Optional[str] = Field(None, description="Organization name")


class VerifyInvitationResponseDTO(BaseModel):
    """DTO for invitation verification response."""

    valid: bool = Field(..., description="Whether the invitation is valid")
    invitation: Optional[InvitationResponseDTO] = Field(
        None, description="Invitation details if valid"
    )
    message: str = Field(..., description="Status message")
    invite_link: Optional[str] = Field(None, description="Complete invitation link")


class AcceptInvitationResponseDTO(BaseModel):
    """DTO for accepting invitation response."""

    user: dict = Field(..., description="Created user details")
    invitation: InvitationResponseDTO = Field(
        ..., description="Updated invitation details"
    )
    message: str = Field(..., description="Success message")
