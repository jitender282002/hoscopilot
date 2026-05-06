from typing import Optional

from pydantic import BaseModel, Field


class ActivateOrgUserDTO(BaseModel):
    """DTO for activating org user account."""

    reason: Optional[str] = Field(
        None, max_length=500, description="Reason for activation (audit log)"
    )


class DeactivateOrgUserDTO(BaseModel):
    """DTO for deactivating org user account."""

    reason: Optional[str] = Field(
        None, max_length=500, description="Reason for deactivation (audit log)"
    )
