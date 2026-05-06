from __future__ import annotations

from abc import ABC
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from app.domain.shared.mixins.timestamps import utcnow


@dataclass(frozen=True)
class DomainEvent(ABC):
    """Base class for all domain events."""

    event_type: str = field(init=False)
    occurred_at: datetime = field(default_factory=utcnow, init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "event_type", self.__class__.__name__)


@dataclass(frozen=True)
class DomainAuditEvent:
    actor_admin_id: int | None = None
    actor_org_user_id: int | None = None
    organization_id: int | None = None

    target_type: Any = None
    target_id: str = ""

    action: Any = None
    severity: Any = None

    old_data: dict | None = None
    new_data: dict | None = None

    ip_address: str | None = None
    user_agent: str | None = None
    request_id: str | None = None

    occurred_at: datetime = field(default_factory=utcnow)
