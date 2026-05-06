"""Expanded Event publisher that handles domain events by routing them to appropriate handlers."""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.shared.events import DomainEvent
from app.infrastructure.events.config import EventPublisherConfig
from app.infrastructure.events.handlers import (
    AuditEventHandler,
    NotificationEventHandler,
    WebhookEventHandler,
    MetricsEventHandler,
)
from app.infrastructure.events.router import EventRouter
from app.infrastructure.services.audit_logger import AuditLogger

logger = logging.getLogger(__name__)


class EventPublisher:
    """Event publisher that handles domain events by routing them to appropriate handlers.

    This expanded version supports:
    - Multiple event handlers (audit, notification, webhook, metrics)
    - Concurrent handler execution
    - Configurable routing rules
    - Comprehensive metrics and monitoring
    - Webhook delivery with retries
    - Integration with notification system
    """

    def __init__(
        self,
        audit_logger: AuditLogger | None = None,
        config: EventPublisherConfig | None = None,
        notification_service: Any = None,
        security_logs_repository: Any = None,
    ):
        self._audit_logger = audit_logger or AuditLogger()
        self._config = config or EventPublisherConfig()
        self._notification_service = notification_service
        self._security_logs_repository = security_logs_repository

        # Initialize router and handlers
        self._router = EventRouter()
        self._setup_handlers()

    def _setup_handlers(self) -> None:
        """Setup event handlers based on configuration."""
        if not self._config.enabled:
            logger.info("Event publisher is disabled")
            return

        # Always add audit handler (for backward compatibility)
        if self._config.audit.get("enabled", True):
            audit_handler = AuditEventHandler(self._audit_logger)
            self._router.add_handler(audit_handler)
            logger.info("Audit event handler added")

        # Add security handler if repository is available
        if self._security_logs_repository:
            from app.infrastructure.events.handlers.security import SecurityEventHandler

            security_handler = SecurityEventHandler(self._security_logs_repository)
            self._router.add_handler(security_handler)
            logger.info("Security event handler added")

        # Add notification handler if enabled
        if self._config.notification.enabled:
            notification_handler = NotificationEventHandler(
                notification_service=self._notification_service,
                enabled=False,  # Temporarily disabled to debug hanging issue
                event_types=self._config.notification.event_types,
                severities=self._config.notification.severities,
                actions=self._config.notification.actions,
            )
            self._router.add_handler(notification_handler)
            logger.info("Notification event handler added (disabled for debugging)")

        # Add webhook handlers if configured
        if self._config.webhooks:
            webhook_handler = WebhookEventHandler(
                webhook_configs=[
                    w.to_dict() if hasattr(w, "to_dict") else self._webhook_to_dict(w)
                    for w in self._config.webhooks
                ],
                enabled=True,
            )
            self._router.add_handler(webhook_handler)
            logger.info(
                f"Webhook event handler added with {len(self._config.webhooks)} webhooks"
            )

        # Add metrics handler if enabled
        if self._config.metrics.enabled:
            metrics_handler = MetricsEventHandler()
            self._router.add_handler(metrics_handler)
            logger.info("Metrics event handler added")

    def _webhook_to_dict(self, webhook: Any) -> Dict[str, Any]:
        """Convert webhook config to dictionary."""
        return {
            "name": webhook.name,
            "url": webhook.url,
            "method": webhook.method,
            "headers": webhook.headers,
            "secret": webhook.secret,
            "event_types": webhook.event_types,
            "severities": webhook.severities,
            "actions": webhook.actions,
            "enabled": webhook.enabled,
        }

    async def publish(
        self,
        event: DomainEvent,
        session: AsyncSession | None = None,
        correlation_id: str | None = None,
    ) -> Dict[str, Any]:
        """
        Publish a domain event to appropriate handlers.

        Args:
            event: Domain event to publish
            session: Database session for persistence operations
            correlation_id: Optional correlation ID for tracking

        Returns:
            Dictionary with processing summary and metrics
        """
        if session is None:
            logger.warning("No session provided for event publishing")
            return {
                "success": False,
                "message": "No session provided",
                "event_id": None,
                "handlers_processed": 0,
            }

        if not self._config.enabled:
            logger.debug("Event publisher is disabled, skipping event")
            return {
                "success": True,
                "message": "Event publisher disabled",
                "event_id": None,
                "handlers_processed": 0,
            }

        try:
            # Route event through handlers
            summary = await self._router.route_event(event, session, correlation_id)

            # Return summary information
            return {
                "success": summary.is_success,
                "message": self._get_summary_message(summary),
                "event_id": summary.event_id,
                "handlers_processed": summary.total_handlers,
                "successful_handlers": summary.successful_handlers,
                "failed_handlers": summary.failed_handlers,
                "retried_handlers": summary.retried_handlers,
                "processing_time_ms": summary.processing_time_ms,
                "has_failures": summary.has_failures,
                "has_retries": summary.has_retries,
            }

        except Exception as e:
            logger.error(
                f"Error publishing event {event.__class__.__name__}: {str(e)}",
                exc_info=True,
            )
            return {
                "success": False,
                "message": f"Error publishing event: {str(e)}",
                "event_id": None,
                "handlers_processed": 0,
            }

    def _get_summary_message(self, summary) -> str:
        """Get human-readable summary message."""
        if summary.total_handlers == 0:
            return "No handlers processed this event"
        elif summary.is_success:
            return f"Event processed successfully by {summary.successful_handlers} handler(s)"
        elif summary.has_retries:
            return f"Event processed with {summary.retried_handlers} retry(s) and {summary.failed_handlers} failure(s)"
        else:
            return f"Event processed with {summary.failed_handlers} failure(s)"

    def get_metrics(self) -> Optional[Dict[str, Any]]:
        """Get event publishing metrics."""
        return self._router.get_metrics()

    def reset_metrics(self) -> None:
        """Reset event publishing metrics."""
        self._router.reset_metrics()

    def get_handler_info(self) -> Dict[str, Any]:
        """Get information about registered handlers."""
        return {
            "total_handlers": self._router.get_handler_count(),
            "handler_names": self._router.get_handler_names(),
            "config": self._config.to_dict(),
        }

    def add_custom_handler(self, handler: Any) -> None:
        """Add a custom event handler."""
        self._router.add_handler(handler)
        logger.info(f"Custom handler {handler.name} added")

    def remove_handler(self, handler_name: str) -> None:
        """Remove a handler by name."""
        # Find handler by name and remove it
        for handler in self._router.handlers[:]:
            if handler.name == handler_name:
                self._router.remove_handler(handler)
                logger.info(f"Handler {handler_name} removed")
                break

    def update_config(self, config: EventPublisherConfig) -> None:
        """Update publisher configuration and re-setup handlers."""
        self._config = config

        # Clear existing handlers
        self._router = EventRouter()

        # Re-setup handlers with new config
        self._setup_handlers()

        logger.info("Event publisher configuration updated")
