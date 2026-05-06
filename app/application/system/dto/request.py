"""DTOs for system-related requests."""

from pydantic import BaseModel, EmailStr, Field


class ContactUsDTO(BaseModel):
    """DTO for contact us form submission."""

    name: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Full name of the person contacting",
    )
    email: EmailStr = Field(..., description="Email address of the contact person")
    company: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Company name",
    )
    contact_number: str = Field(
        ...,
        min_length=10,
        max_length=20,
        description="Contact phone number",
    )
    notes: str = Field(
        ...,
        min_length=1,
        max_length=5000,
        description="Notes or comments from the contact person",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "name": "John Doe",
                "email": "john.doe@example.com",
                "company": "Acme Corporation",
                "contact_number": "+1-555-123-4567",
                "notes": "I'm interested in learning more about your services.",
            }
        }

