"""Custom Reports domain entities."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Any, Dict, List, Optional

from app.domain.shared.mixins.timestamps import utcnow, TimestampMixin


@dataclass(frozen=True, slots=True)
class CustomReport(TimestampMixin):
    """Domain entity for custom report configuration."""

    report_name: str
    output_filters: List[str]
    x_axis: str
    y_axis: str
    organization_id: Optional[int] = None
    created_by: Optional[int] = None
    configuration: Optional[Dict[str, Any]] = field(default_factory=dict)
    is_active: bool = True
    send_email_daily: bool = False
    id: Optional[int] = None

    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)

    def patch(self, **fields) -> "CustomReport":
        """Return a new instance with updated fields."""
        return replace(self, **fields, updated_at=utcnow())
