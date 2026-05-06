"""Response DTOs for Base API."""

from datetime import datetime
from typing import List, Optional, Dict, Any, Generic, TypeVar

from pydantic import BaseModel, Field, ConfigDict
from app.bot.masking_service import MaskingService

T = TypeVar("T")


class MaskableResponseDTO(BaseModel):
    """Base DTO that supports automated masking of sensitive fields."""

    def mask(self, user_role: Optional[str] = None) -> None:
        """
        Automatically masks fields marked with 'mask' metadata.
        If user_role is 'superadmin', masking is skipped.
        """
        if user_role == "superadmin":
            return

        for field_name, field_info in self.model_fields.items():
            # Check for masking metadata in json_schema_extra
            mask_type = None
            if field_info.json_schema_extra and isinstance(field_info.json_schema_extra, dict):
                mask_type = field_info.json_schema_extra.get("mask")

            if mask_type:
                value = getattr(self, field_name)
                masked_value = MaskingService.mask_value(value, mask_type)
                setattr(self, field_name, masked_value)

            # Recursively mask nested MaskableResponseDTOs or lists of them
            value = getattr(self, field_name)
            if isinstance(value, MaskableResponseDTO):
                value.mask(user_role)
            elif isinstance(value, list):
                for item in value:
                    if isinstance(item, MaskableResponseDTO):
                        item.mask(user_role)


class BaseResponseDTO(BaseModel):
    """Base DTO for base responses."""

    id: int = Field(..., description="Unique base ID")
    name: str = Field(..., description="Base name")
    display_name: str = Field(..., description="Display name")
    description: Optional[str] = Field(None, description="Base description")
    category: str = Field(..., description="Base category")
    status: str = Field(..., description="Base status")
    organization_id: Optional[int] = Field(None, description="Organization ID")
    organization_name: Optional[str] = Field(None, description="Organization name")
    user_id: Optional[int] = Field(None, description="User ID")
    user_name: Optional[str] = Field(None, description="User name")
    configuration: Dict[str, Any] = Field(
        default_factory=dict, description="Base configuration"
    )
    created_by: Optional[int] = Field(
        None, description="ID of the user who created the base"
    )
    created_by_name: Optional[str] = Field(
        None, description="Name of the user who created the base"
    )
    created_at: datetime = Field(..., description="When the base was created")
    updated_at: datetime = Field(..., description="When the base was last updated")
    activated_at: Optional[datetime] = Field(
        None, description="When the base was activated"
    )
    deactivated_at: Optional[datetime] = Field(
        None, description="When the base was deactivated"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional base metadata"
    )


class PaginationMetadataDTO(BaseModel):
    """Pagination metadata for list responses."""

    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    limit: int = Field(..., description="Items per page")
    total_pages: int = Field(..., description="Total number of pages")


class BaseListResponseDTO(BaseModel, Generic[T]):
    """DTO for paginated list of bases."""

    items: List[T] = Field(..., description="List of bases")
    pagination: PaginationMetadataDTO = Field(..., description="Pagination metadata")


class CreateBaseResponseDTO(BaseModel):
    """Response DTO for creating a base."""

    id: int = Field(..., description="The ID of the created base")
    status: str = Field(..., description="Creation status")
    message: str = Field(..., description="Status message")
    created_at: datetime = Field(..., description="When the base was created")


class UpdateBaseResponseDTO(BaseModel):
    """Response DTO for updating a base."""

    id: int = Field(..., description="The ID of the updated base")
    status: str = Field(..., description="Update status")
    message: str = Field(..., description="Status message")
    updated_at: datetime = Field(..., description="When the base was updated")


class DeleteBaseResponseDTO(BaseModel):
    """Response DTO for deleting a base."""

    id: int = Field(..., description="The ID of the deleted base")
    status: str = Field(..., description="Deletion status")
    message: str = Field(..., description="Status message")
    deleted_at: datetime = Field(..., description="When the base was deleted")


class ActivateBaseResponseDTO(BaseModel):
    """Response DTO for activating a base."""

    id: int = Field(..., description="The ID of the activated base")
    status: str = Field(..., description="Activation status")
    message: str = Field(..., description="Status message")
    activated_at: datetime = Field(..., description="When the base was activated")
    activated_by: int = Field(..., description="ID of the user who activated the base")


class DeactivateBaseResponseDTO(BaseModel):
    """Response DTO for deactivating a base."""

    id: int = Field(..., description="The ID of the deactivated base")
    status: str = Field(..., description="Deactivation status")
    message: str = Field(..., description="Status message")
    deactivated_at: datetime = Field(..., description="When the base was deactivated")
    deactivated_by: int = Field(
        ..., description="ID of the user who deactivated the base"
    )


class ValidateBaseResponseDTO(BaseModel):
    """Response DTO for validating a base."""

    base_id: Optional[int] = Field(None, description="Base ID")
    is_valid: bool = Field(..., description="Whether the base is valid")
    status: str = Field(..., description="Validation status")
    message: str = Field(..., description="Status message")
    validated_at: datetime = Field(..., description="When the base was validated")
    errors: List[str] = Field(default_factory=list, description="Validation errors")
    warnings: List[str] = Field(default_factory=list, description="Validation warnings")


class BaseStatsResponseDTO(BaseModel):
    """DTO for base statistics."""

    total_bases: int = Field(..., description="Total number of bases")
    bases_by_status: Dict[str, int] = Field(..., description="Count of bases by status")
    bases_by_category: Dict[str, int] = Field(
        ..., description="Count of bases by category"
    )
    active_bases: int = Field(..., description="Number of active bases")
    inactive_bases: int = Field(..., description="Number of inactive bases")
    system_bases: int = Field(..., description="Number of system bases")
    custom_bases: int = Field(..., description="Number of custom bases")
    bases_timeline: Dict[str, int] = Field(..., description="Base creation timeline")
    last_updated: datetime = Field(
        ..., description="When the statistics were last updated"
    )
