from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field

from app.domain.admin_users.entities import AdminUser


class BulkCreateResultDTO(BaseModel):
    """DTO for bulk create operation results.

    This DTO is used to return the results of a bulk create operation,
    including both successful and failed creations. It ensures consistent
    serialization of the response with proper handling of nested objects.
    """

    success: bool = Field(..., description="Whether the bulk operation was successful")
    created_count: int = Field(..., description="Number of users successfully created")
    failed_count: int = Field(
        ..., description="Number of users that failed to be created"
    )
    created_users: list[Optional[AdminUser]] = Field(
        default_factory=list, description="List of successfully created users"
    )
    errors: list[dict] = Field(
        default_factory=list, description="List of error details for failed creations"
    )

    def model_dump(self, **kwargs):
        """Custom model dump to ensure clean serialization without duplicates.

        Handles nested AdminUser objects and ensures consistent field ordering.
        """
        data = super().model_dump(**kwargs)

        # Convert AdminUser objects to dict if needed
        if "created_users" in data and data["created_users"]:
            data["created_users"] = [
                user.to_dict() if hasattr(user, "to_dict") else user
                for user in data["created_users"]
            ]

        # Ensure consistent field ordering
        field_order = [
            "success",
            "created_count",
            "failed_count",
            "created_users",
            "errors",
        ]
        return {k: data[k] for k in field_order if k in data}
