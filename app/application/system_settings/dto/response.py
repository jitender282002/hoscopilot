"""System Settings Response DTOs."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional, Dict, Any

from pydantic import BaseModel

from app.domain.system_settings.entities import SettingType, SettingCategory


class SystemSettingResponseDTO(BaseModel):
    """System setting response DTO."""

    id: Optional[int]
    key: str
    value: Any
    default_value: Any
    type: SettingType
    category: SettingCategory
    description: str
    is_public: bool
    is_editable: bool
    created_at: datetime
    updated_at: datetime
    updated_by: Optional[int]


class SystemSettingListResponseDTO(BaseModel):
    """System setting list response DTO."""

    settings: List[SystemSettingResponseDTO]
    total: int
    page: int
    limit: int


class UpdateSystemSettingDTO(BaseModel):
    """Update system setting request DTO."""

    value: Any


class CreateSystemSettingDTO(BaseModel):
    """Create system setting request DTO."""

    key: str
    value: Any
    default_value: Any
    type: SettingType
    category: SettingCategory
    description: str
    is_public: bool = False
    is_editable: bool = True


class BulkUpdateSystemSettingDTO(BaseModel):
    """Bulk update system settings request DTO."""

    settings: Dict[str, Any]


class SystemSettingCategoryDTO(BaseModel):
    """System setting category DTO."""

    value: str
    description: str


class SystemSettingTypeDTO(BaseModel):
    """System setting type DTO."""

    value: str
    description: str


class ExportSystemSettingsResponseDTO(BaseModel):
    """Export system settings response DTO."""

    settings: Dict[str, Any]
    exported_at: datetime
    format: str
