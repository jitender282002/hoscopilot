from typing import List, Optional

from pydantic import BaseModel, Field, ConfigDict, field_validator

from .base import AdminBaseDTO


class PaginationMetadata(BaseModel):
    """Metadata for paginated responses."""

    total: int = Field(..., description="Total number of items across all pages")
    page: int = Field(..., description="Current page number (1-based)", ge=1)
    page_size: int = Field(..., description="Number of items per page", ge=1, le=200)
    total_pages: int = Field(..., description="Total number of pages", ge=0)
    has_next: bool = Field(..., description="Whether there is a next page")
    has_previous: bool = Field(..., description="Whether there is a previous page")
    first_item: Optional[int] = Field(
        None, description="Index of the first item on the current page (1-based)"
    )
    last_item: Optional[int] = Field(
        None, description="Index of the last item on the current page (1-based)"
    )

    model_config = ConfigDict(from_attributes=True)


class AdminResponseDTO(AdminBaseDTO):
    """Detailed DTO for admin user responses.

    This DTO ensures clean serialization of admin user data by:
    1. Explicitly defining all fields to prevent duplicates
    2. Properly handling value objects and enums
    3. Using a custom model_dump to ensure consistent output
    4. Preventing double-serialization of nested objects
    """

    model_config = ConfigDict(from_attributes=True)

    def model_dump(self, **kwargs) -> dict:
        """Custom model dump to ensure clean serialization without duplicates.

        Handles:
        - None values for required fields
        - Proper serialization of value objects and enums
        - Prevention of double-serialization
        - Consistent field ordering
        """
        # Get the base model dump
        data = super().model_dump(**kwargs)

        # Define field order for consistent output
        field_order = [
            "id",
            "name",
            "email",
            "username",
            "role",
            "is_active",
            "created_at",
            "updated_at",
            "last_login_at",
        ]

        # Process and validate fields
        result = {}
        for field in field_order:
            if field in data:
                value = data[field]
                # Handle None values for required fields
                if value is None and field in ["email", "username", "role"]:
                    value = ""
                # Handle value objects and enums
                elif hasattr(value, "value"):
                    value = str(value.value)
                result[field] = value

        return result

    @field_validator("email", "username", "role", mode="before")
    @classmethod
    def normalize_value_objects(cls, v):
        """Normalize value objects and enums to their string representation.

        Args:
            v: The value to normalize (could be a value object, enum, or primitive)

        Returns:
            The normalized string representation of the value

        Note:
            This is called during model validation to ensure consistent data types.
            It handles None values and various input types gracefully.
        """
        if v is None:
            return ""
        if hasattr(v, "value"):  # Handle value objects and enums
            return str(v.value)
        return str(v) if v is not None else ""


class AdminListResponseDTO(BaseModel):
    """DTO for paginated list of admin users with consistent serialization.

    This DTO ensures:
    1. Consistent serialization of admin user items
    2. Proper handling of pagination metadata
    3. Prevention of double-serialization in nested objects
    """

    items: List[AdminResponseDTO] = Field(
        ..., description="List of admin users with consistent serialization"
    )
    pagination: PaginationMetadata = Field(
        ...,
        description="Pagination metadata including total items, pages, and current page",
    )

    model_config = ConfigDict()
