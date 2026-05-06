from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


class UpdateOrganizationRequest(BaseModel):
    name: Optional[str] = Field(
        None, min_length=1, max_length=255, description="Organization name"
    )
    external_ref: Optional[str] = Field(
        None, max_length=255, description="External reference"
    )

    model_config = ConfigDict(from_attributes=True)
