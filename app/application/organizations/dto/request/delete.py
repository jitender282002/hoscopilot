from typing import Optional

from pydantic import BaseModel, Field


class DeleteOrganizationDTO(BaseModel):
    """
    Data Transfer Object for deleting an organization.

    Attributes:
        reason: Optional reason for deletion
    """

    reason: Optional[str] = Field(
        None,
        description="Optional reason for deletion",
        max_length=500,
    )
