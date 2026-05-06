from __future__ import annotations

from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from datetime import datetime


class DashboardSectionResponseDTO(BaseModel):
    """Response DTO for a single dashboard section configuration."""

    id: int
    section_id: str
    position: int
    is_visible: bool
    width: Optional[int] = None
    height: Optional[int] = None
    configuration: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class DashboardLayoutResponseDTO(BaseModel):
    """Response DTO for user dashboard layout."""

    user_id: int
    user_type: str
    sections: List[DashboardSectionResponseDTO] = Field(
        default_factory=list, description="List of dashboard sections ordered by position"
    )


class SaveDashboardLayoutResponseDTO(BaseModel):
    """Response DTO for saving dashboard layout."""

    success: bool
    message: str
    layout: Optional[DashboardLayoutResponseDTO] = None
