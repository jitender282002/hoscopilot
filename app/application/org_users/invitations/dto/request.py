"""Request DTOs for Invitation API."""

from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any

from pydantic import BaseModel, Field, EmailStr, field_validator, ValidationInfo


class InvitationStatus(str, Enum):
    """Enumeration of invitation statuses."""

    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    DELETED = "deleted"


class InvitationType(str, Enum):
    """Enumeration of invitation types."""

    ORGANIZATION = "organization"
    TEAM = "team"
    PROJECT = "project"
    ROLE = "role"
    SYSTEM = "system"
    CUSTOM = "custom"


class CreateInvitationDTO(BaseModel):
    """DTO for creating a new invitation."""

    email: EmailStr = Field(..., description="Email address of the invitee")
    invitation_type: InvitationType = Field(..., description="Type of invitation")
    organization_id: int = Field(..., description="Organization ID")
    role_id: Optional[int] = Field(None, description="Role ID to assign")
    team_id: Optional[int] = Field(None, description="Team ID (if team invitation)")
    project_id: Optional[int] = Field(
        None, description="Project ID (if project invitation)"
    )
    permissions: List[str] = Field(
        default_factory=list, description="Permissions to grant"
    )
    message: Optional[str] = Field(
        None, description="Personal message to invitee", max_length=1000
    )
    expires_at: Optional[datetime] = Field(None, description="Invitation expiration")
    auto_accept: bool = Field(
        False, description="Whether to auto-accept if user already exists"
    )
    send_email: bool = Field(True, description="Whether to send email invitation")
    custom_fields: Dict[str, Any] = Field(
        default_factory=dict, description="Custom invitation fields"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional invitation metadata"
    )

    @field_validator("expires_at")
    @classmethod
    def validate_expires_at(cls, v):
        if v and v <= datetime.now():
            raise ValueError("Expiration date must be in the future")
        return v

        use_enum_info.data = True


class UpdateInvitationDTO(BaseModel):
    """DTO for updating an existing invitation."""

    role_id: Optional[int] = Field(None, description="New role ID")
    permissions: Optional[List[str]] = Field(
        None, description="New permissions (will replace existing)"
    )
    message: Optional[str] = Field(None, description="Updated message", max_length=1000)
    expires_at: Optional[datetime] = Field(None, description="New expiration date")
    custom_fields: Optional[Dict[str, Any]] = Field(
        None, description="Custom invitation fields (will replace existing)"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional invitation metadata (will be merged with existing)",
    )

    @field_validator("expires_at")
    @classmethod
    def validate_expires_at(cls, v):
        if v and v <= datetime.now():
            raise ValueError("Expiration date must be in the future")
        return v


class GetInvitationDTO(BaseModel):
    """DTO for retrieving a specific invitation."""

    invitation_id: int = Field(..., description="Invitation ID")
    include_token: bool = Field(False, description="Include invitation token")
    include_metadata: bool = Field(True, description="Include invitation metadata")


class ListInvitationsDTO(BaseModel):
    """DTO for listing invitations with filtering and pagination."""

    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )
    organization_id: Optional[int] = Field(
        None, description="Filter by organization ID"
    )
    invitation_type: Optional[InvitationType] = Field(
        None, description="Filter by invitation type"
    )
    status: Optional[InvitationStatus] = Field(None, description="Filter by status")
    role_id: Optional[int] = Field(None, description="Filter by role ID")
    team_id: Optional[int] = Field(None, description="Filter by team ID")
    project_id: Optional[int] = Field(None, description="Filter by project ID")
    email: Optional[EmailStr] = Field(None, description="Filter by email")
    start_date: Optional[datetime] = Field(
        None, description="Filter invitations after this date"
    )
    end_date: Optional[datetime] = Field(
        None, description="Filter invitations before this date"
    )
    search: Optional[str] = Field(None, description="Search by email or message")

    @field_validator("end_date")
    @classmethod
    def validate_dates(cls, v, info: ValidationInfo):
        if (
            "start_date" in info.data
            and v
            and info.data["start_date"]
            and v < info.data["start_date"]
        ):
            raise ValueError("End date must be after start date")
        return v

    @field_validator("search")
    @classmethod
    def validate_search(cls, v):
        if v and len(v) < 2:
            raise ValueError("Search query must be at least 2 characters")
        return v

        use_enum_info.data = True


class DeleteInvitationDTO(BaseModel):
    """DTO for deleting an invitation."""

    invitation_id: int = Field(..., description="Invitation ID")
    confirm: bool = Field(..., description="Confirmation flag")
    reason: Optional[str] = Field(
        None, description="Reason for deletion", max_length=500
    )

    @field_validator("confirm")
    @classmethod
    def validate_confirm(cls, v):
        if not v:
            raise ValueError("Invitation deletion must be confirmed")
        return v


class AcceptInvitationDTO(BaseModel):
    """DTO for accepting an invitation."""

    invitation_id: int = Field(..., description="Invitation ID")
    token: str = Field(..., description="Invitation token")
    user_id: Optional[int] = Field(None, description="User ID (if already registered)")
    accept_terms: bool = Field(True, description="Whether user accepts terms")
    message: Optional[str] = Field(
        None, description="Acceptance message", max_length=500
    )


class RejectInvitationDTO(BaseModel):
    """DTO for rejecting an invitation."""

    invitation_id: int = Field(..., description="Invitation ID")
    token: str = Field(..., description="Invitation token")
    reason: str = Field(
        ..., description="Reason for rejection", min_length=5, max_length=500
    )


class ResendInvitationDTO(BaseModel):
    """DTO for resending an invitation."""

    invitation_id: int = Field(..., description="Invitation ID")
    message: Optional[str] = Field(None, description="New message", max_length=1000)
    extend_expiration: Optional[int] = Field(
        None, description="Extend expiration by days"
    )

    @field_validator("extend_expiration")
    @classmethod
    def validate_extend_expiration(cls, v):
        if v is not None and v < 1:
            raise ValueError("Extension must be at least 1 day")
        return v


class CancelInvitationDTO(BaseModel):
    """DTO for canceling an invitation."""

    invitation_id: int = Field(..., description="Invitation ID")
    cancelled_by: int = Field(
        ..., description="ID of the user canceling the invitation"
    )
    reason: Optional[str] = Field(
        None, description="Reason for cancellation", max_length=500
    )
    notify_invitee: bool = Field(True, description="Whether to notify the invitee")
