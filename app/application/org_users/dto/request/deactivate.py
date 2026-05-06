from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class DeactivateOrgUserDTO(BaseModel):
    """DTO for deactivating an org user."""

    reason: Optional[str] = Field(None, description="Reason for deactivation")
