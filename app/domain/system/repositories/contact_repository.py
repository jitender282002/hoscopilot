from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID

from app.domain.system.models.contact import ContactSubmission


class ContactRepository(ABC):
    """Interface for contact submission persistence."""

    @abstractmethod
    async def save(self, submission: ContactSubmission) -> ContactSubmission:
        """Save a new contact submission."""
        pass

    @abstractmethod
    async def get_by_id(self, submission_id: UUID) -> Optional[ContactSubmission]:
        """Get a submission by ID."""
        pass

    @abstractmethod
    async def list_submissions(
        self, 
        page: int = 1, 
        limit: int = 50,
        resolved: Optional[bool] = None
    ) -> List[ContactSubmission]:
        """List contact submissions with pagination."""
        pass

    @abstractmethod
    async def count(self, resolved: Optional[bool] = None) -> int:
        """Count total submissions."""
        pass
