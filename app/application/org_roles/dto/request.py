from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class CreateOrgRoleDTO(BaseModel):
    organization_id: int = Field(..., description="Organization ID")
    name: str = Field(..., min_length=2, max_length=128, description="Role name")
    permissions: List[str] = Field(default_factory=list, description="Permission keys")


class UpdateOrgRoleDTO(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=128)
    permissions: Optional[List[str]] = None
