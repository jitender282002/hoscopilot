"""Request DTOs for System Settings API."""

from enum import Enum
from typing import Optional, Dict, Any

from pydantic import BaseModel, Field, field_validator, ValidationInfo


class SystemSettingType(str, Enum):
    """Enumeration of system setting types."""

    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    JSON = "json"
    ENCRYPTED = "encrypted"


class SystemSettingCategory(str, Enum):
    """Enumeration of system setting categories."""

    GENERAL = "general"
    SECURITY = "security"
    NOTIFICATION = "notification"
    INTEGRATION = "integration"
    PERFORMANCE = "performance"
    BACKUP = "backup"
    MONITORING = "monitoring"
    COMPLIANCE = "compliance"
    CUSTOM = "custom"


class CreateSystemSettingDTO(BaseModel):
    """DTO for creating a new system setting."""

    key: str = Field(..., description="Setting key", min_length=3, max_length=100)
    value: str = Field(..., description="Setting value")
    setting_type: SystemSettingType = Field(..., description="Setting type")
    category: SystemSettingCategory = Field(..., description="Setting category")
    description: Optional[str] = Field(
        None, description="Setting description", max_length=500
    )
    is_encrypted: bool = Field(
        False, description="Whether the value should be encrypted"
    )
    is_readonly: bool = Field(False, description="Whether the setting is read-only")
    validation_rules: Dict[str, Any] = Field(
        default_factory=dict, description="Validation rules for the setting"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional setting metadata"
    )

    @field_validator("key")
    @classmethod
    def validate_key(cls, v):
        if not v.replace("_", "").replace("-", "").isalnum():
            raise ValueError(
                "Key can only contain alphanumeric characters, underscores, and hyphens"
            )
        return v.lower()

    @field_validator("value")
    @classmethod
    def validate_value(cls, v, info: ValidationInfo):
        if "setting_type" in info.data:
            setting_type = info.data["setting_type"]
            if setting_type == SystemSettingType.INTEGER:
                try:
                    int(v)
                except ValueError:
                    raise ValueError("Value must be an integer for integer type")
            elif setting_type == SystemSettingType.FLOAT:
                try:
                    float(v)
                except ValueError:
                    raise ValueError("Value must be a number for float type")
            elif setting_type == SystemSettingType.BOOLEAN:
                if v.lower() not in ["true", "false", "1", "0", "yes", "no"]:
                    raise ValueError(
                        "Value must be true/false, 1/0, or yes/no for boolean type"
                    )
        return v

        use_enum_info.data = True


class UpdateSystemSettingDTO(BaseModel):
    """DTO for updating an existing system setting."""

    value: Optional[str] = Field(None, description="New setting value")
    description: Optional[str] = Field(
        None, description="Setting description", max_length=500
    )
    validation_rules: Optional[Dict[str, Any]] = Field(
        None, description="Validation rules (will replace existing)"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        None, description="Additional setting metadata (will be merged with existing)"
    )

    @field_validator("value")
    @classmethod
    def validate_value(cls, v):
        # This would need the original setting type for proper validation
        # For now, just basic validation
        if v and len(v) > 10000:
            raise ValueError("Value is too long")
        return v


class GetSystemSettingDTO(BaseModel):
    """DTO for retrieving a specific system setting."""

    setting_key: str = Field(..., description="Setting key")
    include_value: bool = Field(True, description="Include setting value")
    include_metadata: bool = Field(True, description="Include setting metadata")


class ListSystemSettingsDTO(BaseModel):
    """DTO for listing system settings with filtering and pagination."""

    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )
    category: Optional[SystemSettingCategory] = Field(
        None, description="Filter by category"
    )
    setting_type: Optional[SystemSettingType] = Field(
        None, description="Filter by setting type"
    )
    is_encrypted: Optional[bool] = Field(
        None, description="Filter by encryption status"
    )
    is_readonly: Optional[bool] = Field(None, description="Filter by read-only status")
    search: Optional[str] = Field(None, description="Search by key or description")

    @field_validator("search")
    @classmethod
    def validate_search(cls, v):
        if v and len(v) < 2:
            raise ValueError("Search query must be at least 2 characters")
        return v

        use_enum_info.data = True


class DeleteSystemSettingDTO(BaseModel):
    """DTO for deleting a system setting."""

    setting_key: str = Field(..., description="Setting key")
    confirm: bool = Field(..., description="Confirmation flag")
    reason: Optional[str] = Field(
        None, description="Reason for deletion", max_length=500
    )

    @field_validator("confirm")
    @classmethod
    def validate_confirm(cls, v):
        if not v:
            raise ValueError("System setting deletion must be confirmed")
        return v


class BulkUpdateSystemSettingsDTO(BaseModel):
    """DTO for bulk updating system settings."""

    settings: Dict[str, str] = Field(..., description="Setting key to value mapping")
    updated_by: int = Field(..., description="ID of the user updating settings")

    @field_validator("settings")
    @classmethod
    def validate_settings(cls, v):
        if not v:
            raise ValueError("At least one setting must be specified")
        return v


class ResetSystemSettingDTO(BaseModel):
    """DTO for resetting a system setting to default value."""

    setting_key: str = Field(..., description="Setting key")
    confirm: bool = Field(..., description="Confirmation flag")
    reason: Optional[str] = Field(None, description="Reason for reset", max_length=500)

    @field_validator("confirm")
    @classmethod
    def validate_confirm(cls, v):
        if not v:
            raise ValueError("System setting reset must be confirmed")
        return v


class ValidateSystemSettingDTO(BaseModel):
    """DTO for validating a system setting value."""

    setting_key: str = Field(..., description="Setting key")
    value: str = Field(..., description="Value to validate")
