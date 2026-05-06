from typing import Optional

from pydantic import BaseModel, Field


class ActivateOrganizationDTO(BaseModel):
    """DTO for activating organization."""

    reason: Optional[str] = Field(
        None, max_length=500, description="Reason for activation (audit log)"
    )


class DeactivateOrganizationDTO(BaseModel):
    """DTO for deactivating organization."""

    reason: Optional[str] = Field(
        None, max_length=500, description="Reason for deactivation (audit log)"
    )
