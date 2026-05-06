from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class OrgRoleResponseDTO(BaseModel):
    id: int
    organization_id: int
    name: str
    permissions: List[str] = Field(default_factory=list)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
