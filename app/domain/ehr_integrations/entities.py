"""EHR Integration Domain Entity."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from app.domain.shared.entities.base_entity import BaseEntity


class EHRIntegration(BaseEntity):
    """EHR Integration domain entity."""

    organization_id: str
    provider: str  # epic, cerner, allscripts, etc.
    config: dict
    is_active: bool = True
    created_at: datetime = None
    updated_at: Optional[datetime] = None

    def __init__(
        self,
        organization_id: str,
        provider: str,
        config: dict,
        is_active: bool = True,
    ):
        """Initialize EHRIntegration entity."""
        self.organization_id = organization_id
        self.provider = provider
        self.config = config
        self.is_active = is_active
        self.created_at = datetime.now(timezone.utc)
        self.updated_at = None


class EHRDataMapping(BaseEntity):
    """EHR Data Mapping domain entity."""

    integration_id: str
    source_field: str
    target_field: str
    transformation_rules: Optional[dict] = None
    is_active: bool = True

    def __init__(
        self,
        integration_id: str,
        source_field: str,
        target_field: str,
        transformation_rules: Optional[dict] = None,
        is_active: bool = True,
    ):
        """Initialize EHRDataMapping entity."""
        self.integration_id = integration_id
        self.source_field = source_field
        self.target_field = target_field
        self.transformation_rules = transformation_rules
        self.is_active = is_active
