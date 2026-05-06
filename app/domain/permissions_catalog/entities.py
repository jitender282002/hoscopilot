"""Permissions Catalog Domain Entity."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from app.domain.shared.entities.base_entity import BaseEntity


class Permission(BaseEntity):
    """Permission domain entity."""

    resource: str
    action: str
    description: Optional[str] = None
    created_at: datetime = None

    def __init__(
        self,
        resource: str,
        action: str,
        description: Optional[str] = None,
    ):
        """Initialize Permission entity."""
        self.resource = resource
        self.action = action
        self.description = description
        self.created_at = datetime.now(timezone.utc)
