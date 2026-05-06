from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class ContactSubmission(BaseModel):
    """Domain entity for a contact form submission."""
    
    model_config = ConfigDict(from_attributes=True)

    id: UUID = Field(default_factory=uuid4)
    name: str
    email: str
    company: str
    contact_number: str
    notes: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Metadata
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    resolved: bool = False
    
    @classmethod
    def create(
        cls,
        name: str,
        email: str,
        company: str,
        contact_number: str,
        notes: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> "ContactSubmission":
        return cls(
            name=name,
            email=email,
            company=company,
            contact_number=contact_number,
            notes=notes,
            ip_address=ip_address,
            user_agent=user_agent
        )

    def mark_as_resolved(self) -> None:
        self.resolved = True
