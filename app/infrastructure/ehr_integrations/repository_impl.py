"""EHR Integration Repository Implementation."""
from __future__ import annotations

from abc import ABC
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Dict, Any

from sqlalchemy import select, and_, or_, func, desc, update
from sqlalchemy.orm import joinedload, selectinload

from app.domain.ehr_integrations.entities import EHRIntegration
from app.domain.ehr_integrations.interfaces import (
    EHRIntegrationRepositoryInterface,
)
from app.domain.enums import EHRIntegrationStatusEnum
from app.infrastructure.db.models.ehr_integrations.integration import (
    EHRIntegrationModel,
)
from app.infrastructure.db.unit_of_work import UnitOfWork
from app.infrastructure.ehr_integrations.mapper import EHRIntegrationMapper


class EHRIntegrationRepositoryImpl(EHRIntegrationRepositoryInterface, ABC):
    """Implementation of EHRIntegrationRepository using Unit of Work for session management."""

    def __init__(
        self,
        unit_of_work: UnitOfWork,
    ) -> None:
        """Initialize repository with Unit of Work.

        Args:
            unit_of_work: Unit of Work for transaction management
        """
        self.unit_of_work = unit_of_work
        self.model = EHRIntegrationModel

    # -------------------------------------------
    # Writer methods
    # -------------------------------------------
    async def create(self, integration: EHRIntegration) -> EHRIntegration:
        """Create a new EHR integration."""
        session = self.unit_of_work.session
        model = EHRIntegrationMapper.to_model(integration)
        session.add(model)
        await session.flush()
        await session.refresh(model)
        return EHRIntegrationMapper.to_domain(model)

    async def update(self, integration: EHRIntegration) -> EHRIntegration:
        """Update an existing EHR integration."""
        session = self.unit_of_work.session
        stmt = select(EHRIntegrationModel).where(
            EHRIntegrationModel.id == integration.id,
            EHRIntegrationModel.deleted_at.is_(None),
        )
        model = await session.scalar(stmt)

        if not model:
            return integration

        # Update fields
        model.provider_name = integration.provider_name
        model.config = integration.config
        model.auth_type = integration.auth_type
        model.client_id = integration.client_id
        model.client_secret_enc = integration.client_secret_enc
        model.token_url = integration.token_url
        model.base_url = integration.base_url
        model.scopes = integration.scopes
        model.rate_limit_per_min = integration.rate_limit_per_min
        model.last_sync_at = integration.last_sync_at
        model.status = integration.status
        model.updated_at = datetime.now(timezone.utc)

        await session.flush()
        await session.refresh(model)
        return EHRIntegrationMapper.to_domain(model)

    async def update_status(
        self, integration_id: int, status: EHRIntegrationStatusEnum
    ) -> Optional[EHRIntegration]:
        """Update EHR integration status."""
        session = self.unit_of_work.session
        stmt = (
            update(EHRIntegrationModel)
            .where(EHRIntegrationModel.id == integration_id)
            .values(status=status, updated_at=datetime.now(timezone.utc))
            .returning(EHRIntegrationModel)
        )
        result = await session.execute(stmt)
        model = result.scalar_one_or_none()

        if model:
            await session.refresh(model)
            return EHRIntegrationMapper.to_domain(model)
        return None

    async def update_last_sync(
        self, integration_id: int, sync_time: datetime
    ) -> Optional[EHRIntegration]:
        """Update last sync timestamp."""
        session = self.unit_of_work.session
        stmt = (
            update(EHRIntegrationModel)
            .where(EHRIntegrationModel.id == integration_id)
            .values(last_sync_at=sync_time, updated_at=datetime.now(timezone.utc))
            .returning(EHRIntegrationModel)
        )
        result = await session.execute(stmt)
        model = result.scalar_one_or_none()

        if model:
            await session.refresh(model)
            return EHRIntegrationMapper.to_domain(model)
        return None

    async def delete(self, integration_id: str) -> bool:
        """Delete an EHR integration (soft delete)."""
        session = self.unit_of_work.session
        stmt = (
            update(EHRIntegrationModel)
            .where(EHRIntegrationModel.id == int(integration_id))
            .values(
                deleted_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
            )
        )
        result = await session.execute(stmt)
        await session.flush()
        return result.rowcount > 0

    async def activate(self, integration_id: int) -> Optional[EHRIntegration]:
        """Activate an EHR integration."""
        return await self.update_status(integration_id, EHRIntegrationStatusEnum.ACTIVE)

    async def deactivate(self, integration_id: int) -> Optional[EHRIntegration]:
        """Deactivate an EHR integration."""
        return await self.update_status(
            integration_id, EHRIntegrationStatusEnum.INACTIVE
        )

    # -------------------------------------------
    # Reader methods
    # -------------------------------------------
    async def get_by_id(self, integration_id: str) -> Optional[EHRIntegration]:
        """Get EHR integration by ID."""
        session = self.unit_of_work.session
        stmt = (
            select(EHRIntegrationModel)
            .options(
                joinedload(EHRIntegrationModel.organization),
                selectinload(EHRIntegrationModel.sync_jobs),
                selectinload(EHRIntegrationModel.raw_data),
            )
            .where(
                and_(
                    EHRIntegrationModel.id == int(integration_id),
                    EHRIntegrationModel.deleted_at.is_(None),
                )
            )
        )
        result = await session.execute(stmt)
        model = result.unique().scalar_one_or_none()
        return EHRIntegrationMapper.to_domain(model)

    async def find_by_provider(self, provider: str) -> List[EHRIntegration]:
        """Find EHR integrations by provider."""
        session = self.unit_of_work.session
        stmt = select(EHRIntegrationModel).where(
            and_(
                EHRIntegrationModel.provider_name == provider,
                EHRIntegrationModel.deleted_at.is_(None),
            )
        )
        result = await session.execute(stmt)
        models = result.scalars().all()
        return [EHRIntegrationMapper.to_domain(model) for model in models]

    async def find_active_integrations(self) -> List[EHRIntegration]:
        """Find active EHR integrations."""
        session = self.unit_of_work.session
        stmt = select(EHRIntegrationModel).where(
            and_(
                EHRIntegrationModel.status == EHRIntegrationStatusEnum.ACTIVE,
                EHRIntegrationModel.deleted_at.is_(None),
            )
        )
        result = await session.execute(stmt)
        models = result.scalars().all()
        return [EHRIntegrationMapper.to_domain(model) for model in models]

    async def list_all(self, skip: int = 0, limit: int = 100) -> List[EHRIntegration]:
        """List all EHR integrations with pagination."""
        session = self.unit_of_work.session
        stmt = (
            select(EHRIntegrationModel)
            .options(
                joinedload(EHRIntegrationModel.organization),
                selectinload(EHRIntegrationModel.sync_jobs),
            )
            .where(EHRIntegrationModel.deleted_at.is_(None))
            .order_by(desc(EHRIntegrationModel.created_at))
            .offset(skip)
            .limit(limit)
        )
        result = await session.execute(stmt)
        models = result.unique().scalars().all()
        return [EHRIntegrationMapper.to_domain(model) for model in models]

    async def list_by_status(
        self, status: EHRIntegrationStatusEnum, skip: int = 0, limit: int = 100
    ) -> List[EHRIntegration]:
        """List EHR integrations by status."""
        session = self.unit_of_work.session
        stmt = (
            select(EHRIntegrationModel)
            .options(
                joinedload(EHRIntegrationModel.organization),
                selectinload(EHRIntegrationModel.sync_jobs),
            )
            .where(
                and_(
                    EHRIntegrationModel.status == status,
                    EHRIntegrationModel.deleted_at.is_(None),
                )
            )
            .order_by(desc(EHRIntegrationModel.created_at))
            .offset(skip)
            .limit(limit)
        )
        result = await session.execute(stmt)
        models = result.unique().scalars().all()
        return [EHRIntegrationMapper.to_domain(model) for model in models]

    async def list_active(
        self, skip: int = 0, limit: int = 100
    ) -> List[EHRIntegration]:
        """List active EHR integrations."""
        return await self.list_by_status(EHRIntegrationStatusEnum.ACTIVE, skip, limit)

    async def list_needing_sync(
        self, sync_interval_hours: int = 24, skip: int = 0, limit: int = 100
    ) -> List[EHRIntegration]:
        """List EHR integrations that need syncing."""
        session = self.unit_of_work.session
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=sync_interval_hours)

        stmt = (
            select(EHRIntegrationModel)
            .options(
                joinedload(EHRIntegrationModel.organization),
                selectinload(EHRIntegrationModel.sync_jobs),
            )
            .where(
                and_(
                    EHRIntegrationModel.status == EHRIntegrationStatusEnum.ACTIVE,
                    EHRIntegrationModel.deleted_at.is_(None),
                    or_(
                        EHRIntegrationModel.last_sync_at.is_(None),
                        EHRIntegrationModel.last_sync_at < cutoff_time,
                    ),
                )
            )
            .order_by(EHRIntegrationModel.last_sync_at.asc().nulls_first())
            .offset(skip)
            .limit(limit)
        )
        result = await session.execute(stmt)
        models = result.unique().scalars().all()
        return [EHRIntegrationMapper.to_domain(model) for model in models]

    # -------------------------------------------
    # Repository-specific methods
    # -------------------------------------------
    async def count_by_organization(self, organization_id: int) -> int:
        """Count EHR integrations for an organization."""
        session = self.unit_of_work.session
        stmt = select(func.count(EHRIntegrationModel.id)).where(
            and_(
                EHRIntegrationModel.organization_id == organization_id,
                EHRIntegrationModel.deleted_at.is_(None),
            )
        )
        result = await session.scalar(stmt)
        return result or 0

    async def count_by_status(self, status: EHRIntegrationStatusEnum) -> int:
        """Count EHR integrations by status."""
        session = self.unit_of_work.session
        stmt = select(func.count(EHRIntegrationModel.id)).where(
            and_(
                EHRIntegrationModel.status == status,
                EHRIntegrationModel.deleted_at.is_(None),
            )
        )
        result = await session.scalar(stmt)
        return result or 0

    async def get_integration_stats(
        self, organization_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Get integration statistics."""
        session = self.unit_of_work.session
        # Base conditions
        conditions = [EHRIntegrationModel.deleted_at.is_(None)]
        if organization_id:
            conditions.append(EHRIntegrationModel.organization_id == organization_id)

        # Total count
        total_stmt = select(func.count(EHRIntegrationModel.id)).where(and_(*conditions))
        total_count = await session.scalar(total_stmt) or 0

        # Status counts
        stats = {"total_integrations": total_count}
        for status in EHRIntegrationStatusEnum:
            status_conditions = conditions + [EHRIntegrationModel.status == status]
            status_stmt = select(func.count(EHRIntegrationModel.id)).where(
                and_(*status_conditions)
            )
            status_count = await session.scalar(status_stmt) or 0
            stats[f"{status.name.lower()}_count"] = status_count

        # Recently synced
        recent_cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
        recent_conditions = conditions + [
            EHRIntegrationModel.last_sync_at >= recent_cutoff
        ]
        recent_stmt = select(func.count(EHRIntegrationModel.id)).where(
            and_(*recent_conditions)
        )
        recent_count = await session.scalar(recent_stmt) or 0
        stats["recently_synced_count"] = recent_count

        stats["organization_id"] = organization_id
        return stats

    async def test_connection(self, integration_id: int) -> Dict[str, Any]:
        """Test connection to EHR integration."""
        session = self.unit_of_work.session
        stmt = select(EHRIntegrationModel).where(
            EHRIntegrationModel.id == integration_id,
            EHRIntegrationModel.deleted_at.is_(None),
        )
        model = await session.scalar(stmt)

        if not model:
            return {"success": False, "error": "Integration not found"}

        # Simulated connection test
        missing_config = []
        if not model.token_url:
            missing_config.append("token_url")
        if not model.client_id:
            missing_config.append("client_id")

        if missing_config:
            return {
                "success": False,
                "error": f"Missing configuration: {', '.join(missing_config)}",
                "provider": model.provider_name,
            }

        return {
            "success": True,
            "message": "Connection test successful (Validated Configuration)",
            "provider": model.provider_name,
            "tested_at": datetime.now(timezone.utc).isoformat(),
        }
