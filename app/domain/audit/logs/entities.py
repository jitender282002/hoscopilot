"""Audit Logs Domain Entity."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional, Dict, Any, Union
from uuid import UUID

from pydantic import Field

from app.domain.shared.entities.base_entity import BaseEntity


class AuditLog(BaseEntity):
    """Audit Log domain entity."""

    # Override id to accept UUID (audit_logs table uses UUID)
    id: Optional[Union[int, str, UUID]] = Field(None, description="Unique identifier (UUID)")
    action: str
    actor_admin_id: Optional[int] = None
    actor_org_user_id: Optional[int] = None
    organization_id: Optional[int] = None
    target_type: Optional[str] = None
    target_id: Optional[str] = None
    severity: Optional[str] = None
    old_data: Optional[dict] = None
    new_data: Optional[dict] = None
    details: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    request_id: Optional[str] = None
    created_at: Optional[datetime] = Field(default_factory=lambda: datetime.now(timezone.utc))
