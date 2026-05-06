from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING

from app.domain.shared.events import DomainAuditEvent
from app.domain.shared.mixins.timestamps import utcnow

if TYPE_CHECKING:
    pass


# ------------------------------------------------------------
# Base Notification Event (inherits DomainAuditEvent)
# ------------------------------------------------------------


@dataclass(frozen=True)
class NotificationEvent(DomainAuditEvent):
    """Base class for all notification events."""

    occurred_at: datetime = field(default_factory=utcnow)


# ------------------------------------------------------------
# Specific domain events
# ------------------------------------------------------------


@dataclass(frozen=True)
class NotificationSent(NotificationEvent):
    """Raised when a notification is successfully sent."""

    notification_type: str | None = None
    recipient_count: int | None = None
    channel: str | None = None  # email, sms, push, etc.


@dataclass(frozen=True)
class NotificationAcknowledged(NotificationEvent):
    """Raised when a notification is acknowledged by the recipient."""

    notification_type: str | None = None
    acknowledged_at: str | None = None


@dataclass(frozen=True)
class NotificationFailed(NotificationEvent):
    """Raised when a notification fails to send."""

    notification_type: str | None = None
    failure_reason: str | None = None
    recipient_count: int | None = None
    channel: str | None = None


# ------------------------------------------------------------
# Event factory functions
# ------------------------------------------------------------


def event_notification_sent(
    target_id: str,
    notification_type: str,
    recipient_count: int = 1,
    channel: str = "email",
    actor_id: int | None = None,
    actor_org_user_id: int | None = None,
    organization_id: int | None = None,
) -> NotificationSent:
    """Create a notification sent event."""
    return NotificationSent(
        actor_admin_id=actor_id,
        actor_org_user_id=actor_org_user_id,
        organization_id=organization_id,
        target_type="notification",
        target_id=target_id,
        action="notification_sent",
        severity="info",
        notification_type=notification_type,
        recipient_count=recipient_count,
        channel=channel,
    )


def event_notification_acknowledged(
    target_id: str,
    notification_type: str,
    acknowledged_at: str | None = None,
    actor_id: int | None = None,
    actor_org_user_id: int | None = None,
    organization_id: int | None = None,
) -> NotificationAcknowledged:
    """Create a notification acknowledged event."""
    return NotificationAcknowledged(
        actor_admin_id=actor_id,
        actor_org_user_id=actor_org_user_id,
        organization_id=organization_id,
        target_type="notification",
        target_id=target_id,
        action="notification_acknowledged",
        severity="info",
        notification_type=notification_type,
        acknowledged_at=acknowledged_at or str(utcnow()),
    )


def event_notification_failed(
    target_id: str,
    notification_type: str,
    failure_reason: str,
    recipient_count: int = 1,
    channel: str = "email",
    actor_id: int | None = None,
    actor_org_user_id: int | None = None,
    organization_id: int | None = None,
) -> NotificationFailed:
    """Create a notification failed event."""
    return NotificationFailed(
        actor_admin_id=actor_id,
        actor_org_user_id=actor_org_user_id,
        organization_id=organization_id,
        target_type="notification",
        target_id=target_id,
        action="notification_failed",
        severity="warning",
        notification_type=notification_type,
        failure_reason=failure_reason,
        recipient_count=recipient_count,
        channel=channel,
    )
