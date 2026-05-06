from typing import Optional

from pydantic import BaseModel, Field


class RestoreOrganizationDTO(BaseModel):
    """DTO for restoring organization."""

    reason: Optional[str] = Field(
        None, max_length=500, description="Reason for restoration (audit log)"
    )
