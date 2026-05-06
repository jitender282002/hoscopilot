"""EHR Integration Repository Interface."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from app.domain.ehr_integrations.entities import EHRIntegration


class EHRIntegrationRepositoryInterface(ABC):
    """Repository interface for EHR integrations."""

    @abstractmethod
    async def create(self, integration: EHRIntegration) -> EHRIntegration:
        """Create a new EHR integration."""
        pass

    @abstractmethod
    async def get_by_id(self, integration_id: str) -> Optional[EHRIntegration]:
        """Get EHR integration by ID."""
        pass

    @abstractmethod
    async def find_by_provider(self, provider: str) -> List[EHRIntegration]:
        """Find EHR integrations by provider."""
        pass

    @abstractmethod
    async def find_active_integrations(self) -> List[EHRIntegration]:
        """Find active EHR integrations."""
        pass

    @abstractmethod
    async def list_all(self, skip: int = 0, limit: int = 100) -> List[EHRIntegration]:
        """List all EHR integrations with pagination."""
        pass

    @abstractmethod
    async def update(self, integration: EHRIntegration) -> EHRIntegration:
        """Update an existing EHR integration."""
        pass

    @abstractmethod
    async def delete(self, integration_id: str) -> bool:
        """Delete an EHR integration (soft delete)."""
        pass
