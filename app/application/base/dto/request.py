"""Request DTOs for Base API."""

from enum import Enum
from typing import Optional, Dict, Any

from pydantic import BaseModel, Field, field_validator, ConfigDict


class BaseStatus(str, Enum):
    """Enumeration of base statuses."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    PENDING = "pending"
    SUSPENDED = "suspended"
    DELETED = "deleted"


class BaseCategory(str, Enum):
    """Enumeration of base categories."""

    SYSTEM = "system"
    USER = "user"
    ORGANIZATION = "organization"
    INTEGRATION = "integration"
    CUSTOM = "custom"


class CreateBaseDTO(BaseModel):
    """DTO for creating a new base."""

    name: str = Field(..., description="Base name", min_length=3, max_length=100)
    display_name: str = Field(
        ..., description="Display name", min_length=3, max_length=100
    )
    description: Optional[str] = Field(
        None, description="Base description", max_length=500
    )
    category: BaseCategory = Field(BaseCategory.CUSTOM, description="Base category")
    organization_id: Optional[int] = Field(
        None, description="Organization ID (if not system)"
    )
    user_id: Optional[int] = Field(None, description="User ID (if user-specific)")
    configuration: Dict[str, Any] = Field(
        default_factory=dict, description="Base configuration"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional base metadata"
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        if not v.replace("_", "").replace("-", "").isalnum():
            raise ValueError(
                "Name can only contain alphanumeric characters, underscores, and hyphens"
            )
        return v.lower()

    model_config = ConfigDict(use_enum_values=True)


class UpdateBaseDTO(BaseModel):
    """DTO for updating an existing base."""

    display_name: Optional[str] = Field(
        None, description="Display name", min_length=3, max_length=100
    )
    description: Optional[str] = Field(
        None, description="Base description", max_length=500
    )
    category: Optional[BaseCategory] = Field(None, description="Base category")
    configuration: Optional[Dict[str, Any]] = Field(
        None, description="Base configuration (will replace existing)"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        None, description="Additional base metadata (will be merged with existing)"
    )

    model_config = ConfigDict(use_enum_values=True)


class GetBaseDTO(BaseModel):
    """DTO for retrieving a specific base."""

    base_id: int = Field(..., description="Base ID")
    include_configuration: bool = Field(True, description="Include base configuration")
    include_metadata: bool = Field(True, description="Include base metadata")


class ListBasesDTO(BaseModel):
    """DTO for listing bases with filtering and pagination."""

    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )
    status: Optional[BaseStatus] = Field(None, description="Filter by status")
    category: Optional[BaseCategory] = Field(None, description="Filter by category")
    organization_id: Optional[int] = Field(
        None, description="Filter by organization ID"
    )
    user_id: Optional[int] = Field(None, description="Filter by user ID")
    search: Optional[str] = Field(None, description="Search by name or display name")

    @field_validator("search")
    @classmethod
    def validate_search(cls, v):
        if v and len(v) < 2:
            raise ValueError("Search query must be at least 2 characters")
        return v

    model_config = ConfigDict(use_enum_values=True)


class DeleteBaseDTO(BaseModel):
    """DTO for deleting a base."""

    base_id: int = Field(..., description="Base ID")
    confirm: bool = Field(..., description="Confirmation flag")
    reason: Optional[str] = Field(
        None, description="Reason for deletion", max_length=500
    )

    @field_validator("confirm")
    @classmethod
    def validate_confirm(cls, v):
        if not v:
            raise ValueError("Base deletion must be confirmed")
        return v


class ActivateBaseDTO(BaseModel):
    """DTO for activating a base."""

    base_id: int = Field(..., description="Base ID")
    activated_by: int = Field(..., description="ID of the user activating the base")
    reason: Optional[str] = Field(
        None, description="Reason for activation", max_length=500
    )


class DeactivateBaseDTO(BaseModel):
    """DTO for deactivating a base."""

    base_id: int = Field(..., description="Base ID")
    deactivated_by: int = Field(..., description="ID of the user deactivating the base")
    reason: Optional[str] = Field(
        None, description="Reason for deactivation", max_length=500
    )


class ValidateBaseDTO(BaseModel):
    """DTO for validating a base."""

    base_id: Optional[int] = Field(None, description="Base ID (if validating existing)")
    base_data: Optional[Dict[str, Any]] = Field(
        None, description="Base data (if validating new)"
    )
    strict_mode: bool = Field(False, description="Strict validation mode")
