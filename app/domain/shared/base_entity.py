from typing import Optional

from pydantic import BaseModel, Field


class BaseEntity(BaseModel):
    """Base entity for all domain entities."""
    id: Optional[int] = Field(None, description="Unique identifier")

    class Config:
        from_attributes = True
        populate_by_name = True
