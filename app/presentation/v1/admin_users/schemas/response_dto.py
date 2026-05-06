from __future__ import annotations

from typing import List, Dict, Any

from pydantic import Field

from app.application.admin_users.dto.response.admin import AdminResponseDTO
from app.application.dtos.base_dto import BaseResponseDTO


class BulkCreateResultDTO(BaseResponseDTO):
    """DTO for bulk create operation results.

    This DTO is used to return the results of a bulk create operation,
    including both successful and failed creations.
    """

    created_count: int = Field(0, description="Number of users successfully created")
    failed_count: int = Field(
        0, description="Number of users that failed to be created"
    )
    created_users: List[AdminResponseDTO] = Field(
        default_factory=list, description="List of successfully created users"
    )
    errors: List[Dict[str, Any]] = Field(
        default_factory=list, description="List of errors for failed creations"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "success": True,
                "message": "Bulk create completed",
                "created_count": 2,
                "failed_count": 1,
                "created_users": [
                    {
                        "id": 1,
                        "email": "user1@example.com",
                        "username": "user1",
                        "name": "User One",
                        "role": "ADMIN",
                        "is_active": True,
                        "created_at": "2023-01-01T00:00:00Z",
                    }
                ],
                "errors": [
                    {"email": "user2@example.com", "error": "Email already in use"}
                ],
            }
        }
    }
