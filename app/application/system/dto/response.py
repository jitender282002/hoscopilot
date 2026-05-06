"""DTOs for system-related responses."""

from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict


class ContactUsResponseDTO(BaseModel):
    """Response DTO for contact us submission."""

    success: bool
    message: str
    message_id: str | None = None

    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "Thank you for contacting us. We'll get back to you soon.",
                "message_id": "0100018a-1234-5678-9abc-def012345678",
            }
        }


class ContactSubmissionResponseDTO(BaseModel):
    """Response DTO for listing contact submissions."""
    
    id: UUID
    name: str
    email: str
    company: str
    contact_number: str
    notes: str
    resolved: bool
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)
