from __future__ import annotations

from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class DashboardSectionDTO(BaseModel):
    """DTO for a single dashboard section configuration."""

    section_id: str = Field(..., description="Identifier for the dashboard section")
    position: int = Field(..., ge=0, description="Display order/position (lower numbers appear first)")
    is_visible: bool = Field(True, description="Whether the section is visible")
    width: Optional[int] = Field(None, ge=1, description="Width in grid units (optional)")
    height: Optional[int] = Field(None, ge=1, description="Height in grid units (optional)")
    configuration: Optional[Dict[str, Any]] = Field(
        default_factory=dict, description="Additional configuration for the section"
    )


class SaveDashboardLayoutDTO(BaseModel):
    """DTO for saving user dashboard layout."""

    sections: List[DashboardSectionDTO] = Field(
        ..., min_length=1, description="List of dashboard sections with their configurations"
    )


class UpdateDashboardSectionDTO(BaseModel):
    """DTO for updating a single dashboard section."""

    position: Optional[int] = Field(None, ge=0, description="Display order/position")
    is_visible: Optional[bool] = Field(None, description="Whether the section is visible")
    width: Optional[int] = Field(None, ge=1, description="Width in grid units")
    height: Optional[int] = Field(None, ge=1, description="Height in grid units")
    configuration: Optional[Dict[str, Any]] = Field(None, description="Additional configuration")
