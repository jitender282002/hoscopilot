from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict

from app.domain.enums import OrganizationStatusEnum


class OrganizationBaseDTO(BaseModel):
    """Base response DTO for organization data.

    This DTO is used for all organization responses to ensure consistent
    data structure and security by controlling which fields are exposed.
    """

    id: int = Field(..., description="Unique identifier for the organization")
    name: str = Field(..., description="Organization name")
    external_ref: Optional[str] = Field(None, description="External reference")
    status: OrganizationStatusEnum = Field(..., description="Organization status")
    is_active: bool = Field(
        ..., description="Whether the organization is currently active"
    )
    is_deleted: bool = Field(
        False, description="Whether the organization is soft-deleted"
    )
    created_by: Optional[int] = Field(None, description="Creator admin user ID")
    created_at: datetime = Field(..., description="Organization creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")
    deleted_at: Optional[datetime] = Field(None, description="Soft delete timestamp")
    deleted_by_admin_id: Optional[int] = Field(
        None, description="Admin user ID who deleted the organization"
    )
    restored_at: Optional[datetime] = Field(None, description="Restoration timestamp")

    model_config = ConfigDict(
        from_attributes=True,
        json_encoders={datetime: lambda v: v.isoformat() if v else None},
    )


class OrganizationResponseDTO(OrganizationBaseDTO):
    """Response DTO for organization data."""

    pass


class OrganizationDetailResponseDTO(OrganizationBaseDTO):
    """Response DTO for detailed organization data."""

    pass
