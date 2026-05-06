"""Base DTO (Data Transfer Object) with common configurations.

This module provides base classes for all DTOs in the application,
with common configurations, mixins, and utilities for Pydantic v2 models.
"""
from datetime import datetime
from typing import Any, Optional, TypeVar, Type, Generic

from pydantic import BaseModel, ConfigDict, Field

# Type variable for BaseDTO subclasses
T = TypeVar("T", bound="BaseDTO")

# Type variable for generic response data
DataT = TypeVar("DataT")


class BaseAuditFieldsMixin:
    """Mixin for common audit fields."""

    created_at: datetime = Field(
        ..., description="Timestamp when the record was created"
    )
    updated_at: Optional[datetime] = Field(
        None, description="Timestamp when the record was last updated"
    )


class SoftDeleteMixin:
    """Mixin for soft delete functionality."""

    deleted_at: Optional[datetime] = Field(
        None, description="Timestamp when the record was deleted"
    )

    @property
    def is_deleted(self) -> bool:
        """Check if the record is soft-deleted."""
        return self.deleted_at is not None


class BaseDTO(BaseModel):
    """Base DTO with common configurations for all DTOs."""

    id: Optional[Any] = Field(None, description="Unique identifier")
    external_id: Optional[str] = Field(
        None, description="External reference ID", max_length=255
    )
    metadata: dict = Field(default_factory=dict, description="Additional metadata")

    model_config = ConfigDict(
        populate_by_name=True,
        from_attributes=True,
        use_enum_values=True,
        extra="ignore",
        arbitrary_types_allowed=True,
    )

    def to_dict(self, **kwargs) -> dict:
        """Convert DTO to dictionary with serialized values."""
        return self.model_dump(**kwargs)

    def to_json(self, **kwargs) -> str:
        """Convert DTO to JSON string."""
        return self.model_dump_json(**kwargs)

    @classmethod
    def get_field_names(cls) -> list[str]:
        """Get all field names defined in the model."""
        return list(cls.model_fields.keys())

    @classmethod
    def from_orm(cls: Type[T], obj: Any) -> T:
        """Convert ORM model to DTO with type safety."""
        return cls.model_validate(obj, from_attributes=True)


class BaseResponseDTO(BaseDTO, Generic[DataT]):
    """Base DTO for API responses."""

    success: bool = Field(True, description="Indicates if the request was successful")
    message: Optional[str] = Field(
        None, description="Optional message describing the result of the operation"
    )
    data: Optional[DataT] = Field(None, description="Response payload")

    model_config = ConfigDict(from_attributes=True)


class PaginatedResponseDTO(BaseResponseDTO[DataT]):
    """Base DTO for paginated API responses."""

    items: list[Any] = Field(default_factory=list, description="List of items")
    total: int = Field(0, description="Total number of items")
    page: int = Field(1, ge=1, description="Current page number")
    page_size: int = Field(10, ge=1, le=100, description="Number of items per page")
    total_pages: int = Field(0, ge=0, description="Total number of pages")

    model_config = ConfigDict(from_attributes=True)
