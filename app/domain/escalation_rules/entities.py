"""Escalation Rules Domain Entity."""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional, Any, List, Dict

from pydantic import Field, ConfigDict

from app.domain.shared.entities.base_entity import BaseEntity

# Type aliases
RuleName = str
NotificationRuleId = str
EscalationLevel = int


class EscalationStatus(str, Enum):
    """Escalation status enumeration."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class EscalationTrigger(str, Enum):
    """Escalation trigger enumeration."""

    TIME_ELAPSED = "time_elapsed"
    STATUS_CHANGED = "status_changed"
    MANUAL = "manual"


class EscalationRule(BaseEntity):
    """Escalation Rule domain entity."""

    # Override BaseEntity.id to be UUID (str)
    id: Optional[str] = Field(None, description="Unique identifier (UUID)")

    organization_id: int = Field(..., description="Organization ID (BigInt)")

    name: RuleName
    notification_rule_id: Optional[
        NotificationRuleId
    ] = None  # Optional in case generic
    level: EscalationLevel = 1
    trigger: EscalationTrigger
    timeout_minutes: int
    channels: List[str] = Field(default_factory=list)
    recipient_roles: List[str] = Field(default_factory=list)
    recipient_users: List[str] = Field(default_factory=list)
    status: EscalationStatus = EscalationStatus.ACTIVE
    conditions: List[Dict[str, Any]] = Field(default_factory=list)
    description: Optional[str] = None

    # DB Model mapping: 'action' might map to channels/recipients combo?
    # For now, we align ID structure.

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    def __init__(
        self,
        organization_id: int,
        name: RuleName,
        trigger: EscalationTrigger,
        timeout_minutes: int,
        status: EscalationStatus,
        conditions: List[Dict[str, Any]],
        level: EscalationLevel = 1,
        notification_rule_id: Optional[NotificationRuleId] = None,
        channels: List[str] = None,
        recipient_roles: List[str] = None,
        recipient_users: List[str] = None,
        description: Optional[str] = None,
        id: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
    ):
        """Initialize EscalationRule entity."""
        super().__init__(
            id=id,
            organization_id=organization_id,
            name=name,
            notification_rule_id=notification_rule_id,
            level=level,
            trigger=trigger,
            timeout_minutes=timeout_minutes,
            channels=channels or [],
            recipient_roles=recipient_roles or [],
            recipient_users=recipient_users or [],
            status=status,
            conditions=conditions,
            description=description,
            created_at=created_at or datetime.now(timezone.utc),
            updated_at=updated_at,
        )

    def should_escalate(self, event_data: Dict[str, Any], elapsed_minutes: int) -> bool:
        """Check if escalation should occur based on event data and timing."""
        if self.status != EscalationStatus.ACTIVE:
            return False

        if self.trigger == EscalationTrigger.TIME_ELAPSED:
            return elapsed_minutes >= self.timeout_minutes

        # Simple condition check
        if self.conditions:
            for condition in self.conditions:
                field = condition.get("field")
                operator = condition.get("operator")
                value = condition.get("value")
                actual = event_data.get(field)

                if operator == "eq" and actual != value:
                    return False

        return True

    def get_timeout_at(self, start_time: datetime) -> datetime:
        """Calculate timeout timestamp."""
        from datetime import timedelta

        return start_time + timedelta(minutes=self.timeout_minutes)


class EscalationCondition(BaseEntity):
    """Escalation Condition domain entity."""

    rule_id: str
    field: str
    operator: str
    value: Any

    def __init__(self, rule_id: str, field: str, operator: str, value: Any):
        super().__init__(
            id=None, rule_id=rule_id, field=field, operator=operator, value=value
        )
