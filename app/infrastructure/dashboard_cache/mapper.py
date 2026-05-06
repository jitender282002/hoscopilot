from __future__ import annotations

from typing import Optional

from app.domain.dashboard_cache.entities import DashboardCache
from app.infrastructure.db.models.dashboard_cache import DashboardCacheModel


class DashboardCacheMapper:
    """Mapper between dashboard cache domain entity and database model."""

    @staticmethod
    def to_model(entity: DashboardCache) -> DashboardCacheModel:
        """Convert domain entity to database model."""
        return DashboardCacheModel(
            id=entity.id,
            organization_id=entity.organization_id,
            widget_key=entity.widget_key,
            data=entity.data,
            refreshed_at=entity.refreshed_at,
        )

    @staticmethod
    def to_domain(model: Optional[DashboardCacheModel]) -> Optional[DashboardCache]:
        """Convert database model to domain entity."""
        if model is None:
            return None

        return DashboardCache(
            id=model.id,
            organization_id=model.organization_id,
            widget_key=model.widget_key,
            data=model.data,
            refreshed_at=model.refreshed_at,
        )
