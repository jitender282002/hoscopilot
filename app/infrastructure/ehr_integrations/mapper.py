from __future__ import annotations

from typing import Optional

from app.domain.ehr_integrations.entities import EHRIntegration
from app.infrastructure.db.models.ehr_integrations.integration import (
    EHRIntegrationModel,
)


class EHRIntegrationMapper:
    """Mapper between EHR integration domain entity and database model."""

    @staticmethod
    def to_model(entity: EHRIntegration) -> EHRIntegrationModel:
        """Convert domain entity to database model."""
        return EHRIntegrationModel(
            id=entity.id,
            organization_id=entity.organization_id,
            provider_name=entity.provider_name,
            config=entity.config,
            auth_type=entity.auth_type,
            client_id=entity.client_id,
            client_secret_enc=entity.client_secret_enc,
            token_url=entity.token_url,
            base_url=entity.base_url,
            scopes=entity.scopes,
            rate_limit_per_min=entity.rate_limit_per_min,
            last_sync_at=entity.last_sync_at,
            status=entity.status,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
            deleted_at=entity.deleted_at,
        )

    @staticmethod
    def to_domain(model: Optional[EHRIntegrationModel]) -> Optional[EHRIntegration]:
        """Convert database model to domain entity."""
        if model is None:
            return None

        return EHRIntegration(
            id=model.id,
            organization_id=model.organization_id,
            provider_name=model.provider_name,
            config=model.config,
            auth_type=model.auth_type,
            client_id=model.client_id,
            client_secret_enc=model.client_secret_enc,
            token_url=model.token_url,
            base_url=model.base_url,
            scopes=model.scopes,
            rate_limit_per_min=model.rate_limit_per_min,
            last_sync_at=model.last_sync_at,
            status=model.status,
            created_at=model.created_at,
            updated_at=model.updated_at,
            deleted_at=model.deleted_at,
        )
