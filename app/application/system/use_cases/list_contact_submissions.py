from typing import List, Optional

from app.domain.system.models.contact import ContactSubmission
from app.domain.system.repositories.contact_repository import ContactRepository
from app.infrastructure.db.unit_of_work import UnitOfWork


class ListContactSubmissionsUseCase:
    """Use case for listing contact form submissions."""

    def __init__(self, contact_repository: ContactRepository, unit_of_work: UnitOfWork):
        self._contact_repository = contact_repository
        self._unit_of_work = unit_of_work

    async def execute(
        self, 
        page: int = 1, 
        limit: int = 50,
        resolved: Optional[bool] = None
    ) -> List[ContactSubmission]:
        """
        List contact submissions.

        Args:
            page: Page number (1-based)
            limit: Number of items per page
            resolved: Filter by resolved status

        Returns:
            List[ContactSubmission]: List of contact submissions
        """
        async with self._unit_of_work:
            return await self._contact_repository.list_submissions(page, limit, resolved)
