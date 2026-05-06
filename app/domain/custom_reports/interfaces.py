"""Repository interface for custom reports."""

from abc import ABC, abstractmethod
from typing import List, Optional

from app.domain.custom_reports.entities import CustomReport


class CustomReportRepositoryInterface(ABC):
    """Repository interface for custom reports."""

    @abstractmethod
    async def create(self, report: CustomReport) -> CustomReport:
        """Create a new custom report."""
        pass

    @abstractmethod
    async def get_by_id(self, report_id: int) -> Optional[CustomReport]:
        """Get custom report by ID."""
        pass

    @abstractmethod
    async def find_by_organization(
        self, organization_id: int, include_inactive: bool = False
    ) -> List[CustomReport]:
        """Find all custom reports for an organization."""
        pass

    @abstractmethod
    async def find_by_user(
        self, user_id: int, include_inactive: bool = False
    ) -> List[CustomReport]:
        """Find all custom reports created by a user."""
        pass

    @abstractmethod
    async def find_with_daily_email_enabled(self) -> List[CustomReport]:
        """Find all custom reports that have send_email_daily=True (for scheduled daily email)."""
        pass

    @abstractmethod
    async def update(self, report: CustomReport) -> CustomReport:
        """Update an existing custom report."""
        pass

    @abstractmethod
    async def delete(self, report_id: int) -> bool:
        """Delete a custom report."""
        pass
