from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.domain.enums import OrganizationStatusEnum


class OrganizationFilters(BaseModel):
    id: Optional[int] = None
    name: Optional[str] = None
    external_ref: Optional[str] = None
    status: Optional[OrganizationStatusEnum] = None
    created_by: Optional[int] = None
    search: Optional[str] = None
    include_deleted: Optional[bool] = None

    model_config = ConfigDict(from_attributes=True)
