"""Escalation Rules Response DTOs."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional, Dict, Any

from pydantic import BaseModel

from app.domain.escalation_rules.entities import EscalationStatus, EscalationTrigger


class EscalationRuleResponseDTO(BaseModel):
    """Escalation rule response DTO."""

    id: str  # UUID
    name: str
    notification_rule_id: Optional[str]  # UUID
    organization_id: int
    level: int
    trigger: EscalationTrigger
    timeout_minutes: int
    channels: List[str]
    recipient_roles: List[str]
    recipient_users: List[int]
    status: EscalationStatus
    conditions: Dict[str, Any]
    description: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]


class EscalationRuleListResponseDTO(BaseModel):
    """Escalation rule list response DTO."""

    rules: List[EscalationRuleResponseDTO]
    total: int
    page: int
    limit: int


class CreateEscalationRuleDTO(BaseModel):
    """Create escalation rule request DTO."""

    notification_rule_id: Optional[str]  # UUID
    organization_id: int
    level: int
    trigger: EscalationTrigger
    timeout_minutes: int
    channels: List[str]
    recipient_roles: List[str]
    recipient_users: List[int]
    conditions: Optional[Dict[str, Any]] = {}
    description: Optional[str] = None


class UpdateEscalationRuleDTO(BaseModel):
    """Update escalation rule request DTO."""

    timeout_minutes: Optional[int] = None
    channels: Optional[List[str]] = None
    recipient_roles: Optional[List[str]] = None
    recipient_users: Optional[List[int]] = None
    conditions: Optional[Dict[str, Any]] = None
    description: Optional[str] = None


class TriggerEscalationDTO(BaseModel):
    """Trigger escalation request DTO."""

    event_data: Dict[str, Any]
    elapsed_minutes: int


class EscalationRuleTestResponseDTO(BaseModel):
    """Escalation rule test response DTO."""

    rule_id: str  # UUID
    rule_name: str
    should_escalate: bool
    timeout_at: datetime
    trigger_reason: str
    event_data: Dict[str, Any]


class EscalationTriggerDTO(BaseModel):
    """Escalation trigger DTO."""

    value: str
    description: str


class EscalationStatusDTO(BaseModel):
    """Escalation status DTO."""

    value: str
    description: str
