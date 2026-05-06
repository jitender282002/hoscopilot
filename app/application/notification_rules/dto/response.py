"""Notification Rules Response DTOs."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional, Dict, Any

from pydantic import BaseModel

from app.domain.notification_rules.entities import NotificationChannel, NotificationPriority


class NotificationRuleResponseDTO(BaseModel):
    """Notification rule response DTO."""
    id: int
    name: str
    description: Optional[str]
    event_type: str
    channel: NotificationChannel
    priority: NotificationPriority
    template_id: Optional[int]
    conditions: Dict[str, Any]
    is_active: bool
    created_at: datetime
    updated_at: datetime


class NotificationRuleListResponseDTO(BaseModel):
    """Notification rule list response DTO."""
    rules: List[NotificationRuleResponseDTO]
    total: int
    page: int
    limit: int


class CreateNotificationRuleDTO(BaseModel):
    """Create notification rule request DTO."""
    name: str
    description: Optional[str] = None
    event_type: str
    channel: NotificationChannel
    priority: NotificationPriority
    template_id: Optional[int] = None
    conditions: Dict[str, Any] = {}
    is_active: bool = True
    organization_id: int


class UpdateNotificationRuleDTO(BaseModel):
    """Update notification rule request DTO."""
    name: str
    description: Optional[str] = None
    event_type: str
    channel: NotificationChannel
    priority: NotificationPriority
    template_id: Optional[int] = None
    conditions: Dict[str, Any] = {}
    is_active: bool = True


class TestNotificationRuleResponseDTO(BaseModel):
    """Test notification rule response DTO."""
    rule_id: int
    rule_name: str
    matches: bool
    event_type: str
    channel: str
    priority: str
    conditions: Dict[str, Any]
    sample_event: Dict[str, Any]


class NotificationRuleTestRequestDTO(BaseModel):
    """Test notification rule request DTO."""
    sample_event: Dict[str, Any]


class NotificationRuleChannelDTO(BaseModel):
    """Notification rule channel DTO."""
    value: str
    description: str


class NotificationRulePriorityDTO(BaseModel):
    """Notification rule priority DTO."""
    value: str
    description: str
