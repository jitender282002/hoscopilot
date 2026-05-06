"""Configuration for event publisher and handlers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class WebhookConfig:
    """Configuration for a single webhook."""

    name: str
    url: str
    method: str = "POST"
    headers: Dict[str, str] = field(default_factory=dict)
    secret: Optional[str] = None
    event_types: List[str] = field(default_factory=list)
    severities: List[str] = field(default_factory=list)
    actions: List[str] = field(default_factory=list)
    enabled: bool = True

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> WebhookConfig:
        """Create webhook config from dictionary."""
        return cls(
            name=data["name"],
            url=data["url"],
            method=data.get("method", "POST"),
            headers=data.get("headers", {}),
            secret=data.get("secret"),
            event_types=data.get("event_types", []),
            severities=data.get("severities", []),
            actions=data.get("actions", []),
            enabled=data.get("enabled", True),
        )


@dataclass
class NotificationConfig:
    """Configuration for notification event handler."""

    enabled: bool = True
    event_types: List[str] = field(default_factory=list)
    severities: List[str] = field(
        default_factory=lambda: ["warning", "error", "critical"]
    )
    actions: List[str] = field(default_factory=list)
    min_severity_for_notification: str = "warning"


@dataclass
class MetricsConfig:
    """Configuration for metrics event handler."""

    enabled: bool = True
    retention_hours: int = 24
    max_events_in_memory: int = 10000


@dataclass
class EventPublisherConfig:
    """Configuration for the event publisher."""

    # General settings
    enabled: bool = True
    concurrent_handlers: bool = True
    max_concurrent_handlers: int = 10

    # Handler configurations
    audit: Dict[str, Any] = field(default_factory=lambda: {"enabled": True})
    notification: NotificationConfig = field(default_factory=NotificationConfig)
    metrics: MetricsConfig = field(default_factory=MetricsConfig)
    webhooks: List[WebhookConfig] = field(default_factory=list)

    # Retry settings
    default_max_retries: int = 3
    default_retry_delay: int = 60

    @classmethod
    def from_settings(cls, settings) -> EventPublisherConfig:
        """Create configuration from Settings object.

        Args:
            settings: An instance of app.core.config.Settings

        Returns:
            EventPublisherConfig: Configured instance
        """
        config = cls()

        # General settings
        config.enabled = settings.EVENT_PUBLISHER_ENABLED
        config.concurrent_handlers = settings.EVENT_PUBLISHER_CONCURRENT
        config.max_concurrent_handlers = settings.EVENT_PUBLISHER_MAX_CONCURRENT

        # Audit handler
        config.audit["enabled"] = settings.EVENT_AUDIT_ENABLED

        # Notification handler
        config.notification.enabled = settings.EVENT_NOTIFICATION_ENABLED
        config.notification.min_severity_for_notification = (
            settings.EVENT_NOTIFICATION_MIN_SEVERITY
        )

        # Metrics handler
        config.metrics.enabled = settings.EVENT_METRICS_ENABLED
        config.metrics.retention_hours = settings.EVENT_METRICS_RETENTION_HOURS
        config.metrics.max_events_in_memory = settings.EVENT_METRICS_MAX_EVENTS

        # Retry settings
        config.default_max_retries = settings.EVENT_DEFAULT_MAX_RETRIES
        config.default_retry_delay = settings.EVENT_DEFAULT_RETRY_DELAY

        # Webhooks from settings
        if settings.EVENT_WEBHOOKS and settings.EVENT_WEBHOOKS.strip():
            try:
                import json

                webhooks_data = json.loads(settings.EVENT_WEBHOOKS)
                config.webhooks = [WebhookConfig.from_dict(w) for w in webhooks_data]
            except (json.JSONDecodeError, KeyError) as e:
                raise ValueError(f"Invalid EVENT_WEBHOOKS configuration: {e}")

        return config

    @classmethod
    def from_env(cls) -> EventPublisherConfig:
        """Create configuration from environment variables.

        Note: This is kept for backward compatibility. Prefer using from_settings()
        with a proper Settings instance.
        """
        from app.core.config import Settings

        return cls.from_settings(Settings())

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> EventPublisherConfig:
        """Create configuration from dictionary."""
        config = cls()

        # General settings
        config.enabled = data.get("enabled", True)
        config.concurrent_handlers = data.get("concurrent_handlers", True)
        config.max_concurrent_handlers = data.get("max_concurrent_handlers", 10)

        # Audit handler
        config.audit = data.get("audit", {"enabled": True})

        # Notification handler
        notification_data = data.get("notification", {})
        config.notification = NotificationConfig(**notification_data)

        # Metrics handler
        metrics_data = data.get("metrics", {})
        config.metrics = MetricsConfig(**metrics_data)

        # Webhooks
        webhooks_data = data.get("webhooks", [])
        config.webhooks = [WebhookConfig.from_dict(w) for w in webhooks_data]

        # Retry settings
        config.default_max_retries = data.get("default_max_retries", 3)
        config.default_retry_delay = data.get("default_retry_delay", 60)

        return config

    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return {
            "enabled": self.enabled,
            "concurrent_handlers": self.concurrent_handlers,
            "max_concurrent_handlers": self.max_concurrent_handlers,
            "audit": self.audit,
            "notification": {
                "enabled": self.notification.enabled,
                "event_types": self.notification.event_types,
                "severities": self.notification.severities,
                "actions": self.notification.actions,
                "min_severity_for_notification": self.notification.min_severity_for_notification,
            },
            "metrics": {
                "enabled": self.metrics.enabled,
                "retention_hours": self.metrics.retention_hours,
                "max_events_in_memory": self.metrics.max_events_in_memory,
            },
            "webhooks": [
                {
                    "name": w.name,
                    "url": w.url,
                    "method": w.method,
                    "headers": w.headers,
                    "event_types": w.event_types,
                    "severities": w.severities,
                    "actions": w.actions,
                    "enabled": w.enabled,
                }
                for w in self.webhooks
            ],
            "default_max_retries": self.default_max_retries,
            "default_retry_delay": self.default_retry_delay,
        }
