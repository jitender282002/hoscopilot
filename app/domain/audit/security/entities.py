"""Audit Security Domain Entity."""
from __future__ import annotations

from datetime import datetime
from typing import Optional, Dict, Any

from pydantic import Field, ConfigDict

from app.domain.audit.security.value_objects import SecurityEventType, SeverityLevel
from app.domain.shared.entities.base_entity import BaseEntity


class AuditSecurityEvent(BaseEntity):
    """Audit Security Event domain entity."""

    # Override BaseEntity.id to be UUID (str)
    id: Optional[str] = Field(None, description="Unique identifier (UUID)")

    # Event Details
    event_type: SecurityEventType = Field(..., description="Type of security event")
    severity: SeverityLevel = Field(..., description="Severity level")
    description: str = Field(..., description="Description of event")

    # Actors & Context
    affected_org_user_id: Optional[int] = Field(None, description="Affected Org User ID")
    triggered_by_admin_id: Optional[int] = Field(None, description="Admin who triggered event")
    organization_id: Optional[int] = Field(None, description="Organization ID")

    # Metadata
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    resource_id: Optional[str] = None
    resource_type: Optional[str] = None
    event_metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, alias="metadata")

    # Timestamp
    occurred_at: datetime = Field(default_factory=datetime.utcnow, alias="timestamp")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        use_enum_values=True
    )

    def __init__(
        self,
        event_type: SecurityEventType,
        severity: SeverityLevel,
        description: str,
        affected_org_user_id: Optional[int] = None,
        triggered_by_admin_id: Optional[int] = None,
        organization_id: Optional[int] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        resource_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        event_metadata: Optional[Dict[str, Any]] = None,
        occurred_at: Optional[datetime] = None,
        id: Optional[str] = None,
    ):
        """Initialize AuditSecurityEvent entity."""
        super().__init__(
            id=id,
            event_type=event_type,
            severity=severity,
            description=description,
            affected_org_user_id=affected_org_user_id,
            triggered_by_admin_id=triggered_by_admin_id,
            organization_id=organization_id,
            ip_address=ip_address,
            user_agent=user_agent,
            resource_id=resource_id,
            resource_type=resource_type,
            event_metadata=event_metadata or {},
            occurred_at=occurred_at or datetime.now(timezone.utc)
        )
