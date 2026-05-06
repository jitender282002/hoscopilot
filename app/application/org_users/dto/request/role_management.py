"""Request DTOs for role management operations."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field

from app.domain.enums.organization import OrgUserRoleEnum


class UserRoleUpdateDTO(BaseModel):
    """DTO for updating a user's role."""

    role: OrgUserRoleEnum = Field(
        ...,
        description="The new role to assign to the user",
        examples=["user", "admin", "manager"],
    )
    reason: Optional[str] = Field(
        None,
        description="Reason for the role change (optional but recommended for audit purposes)",
        max_length=500,
        examples=[
            "User promoted to manage organization settings",
            "Access level reduced due to policy change",
        ],
    )


class UserRoleResponseDTO(BaseModel):
    """DTO for role information response."""

    user_id: int = Field(
        ..., description="Unique identifier of the organization user", examples=[123]
    )
    user_name: str = Field(
        ..., description="Full name of the organization user", examples=["John Doe"]
    )
    user_email: str = Field(
        ...,
        description="Email address of the organization user",
        examples=["john.doe@example.com"],
    )
    current_role: OrgUserRoleEnum = Field(
        ...,
        description="Current role of the user",
        examples=["admin", "user", "manager"],
    )
    previous_role: Optional[OrgUserRoleEnum] = Field(
        None,
        description="Previous role before the latest change (null if no previous changes)",
        examples=["user", "admin", "manager"],
    )
    changed_by: Optional[str] = Field(
        None,
        description="Email of the admin who performed the role change",
        examples=["admin@example.com"],
    )
    changed_at: Optional[str] = Field(
        None,
        description="Timestamp when the role was last changed (ISO 8601 format)",
        examples=["2025-12-01T10:30:00Z"],
    )
    reason: Optional[str] = Field(
        None,
        description="Reason provided for the role change",
        examples=[
            "User promoted to manage organization settings",
            "Access level reduced due to policy change",
        ],
    )
