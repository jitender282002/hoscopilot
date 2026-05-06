"""Base event handler interface and utilities."""

from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from app.domain.shared.events import DomainEvent
from app.infrastructure.events.context import EventContext, EventResult

logger = logging.getLogger(__name__)


class EventHandler(ABC):
    """Base interface for event handlers."""

    def __init__(self, name: Optional[str] = None):
        self.name = name or self.__class__.__name__

    @abstractmethod
    async def can_handle(self, event: DomainEvent) -> bool:
        """Check if this handler can process the given event."""
        pass

    @abstractmethod
    async def handle(self, event: DomainEvent, context: EventContext) -> EventResult:
        """Handle the event and return result."""
        pass

    async def _safe_handle(
        self, event: DomainEvent, context: EventContext
    ) -> EventResult:
        """Safe wrapper for handle method with timing and error handling."""
        start_time = time.time()

        try:
            if not await self.can_handle(event):
                return EventResult.success(
                    handler_name=self.name,
                    message="Event not applicable for this handler",
                )

            result = await self.handle(event, context)

            # Calculate processing time
            processing_time_ms = (time.time() - start_time) * 1000
            result.processing_time_ms = processing_time_ms

            if result.status.value == "success":
                logger.info(
                    f"Event {context.event_id} handled successfully by {self.name} "
                    f"in {processing_time_ms:.2f}ms"
                )
            else:
                logger.warning(
                    f"Event {context.event_id} handled by {self.name} "
                    f"with status {result.status.value}: {result.message}"
                )

            return result

        except Exception as e:
            processing_time_ms = (time.time() - start_time) * 1000
            logger.error(
                f"Event {context.event_id} failed in handler {self.name} "
                f"after {processing_time_ms:.2f}ms: {str(e)}",
                exc_info=True,
            )

            return EventResult.failure(
                handler_name=self.name, error=e, processing_time_ms=processing_time_ms
            )


class BaseEventHandler(EventHandler):
    """Base implementation with common functionality."""

    def __init__(self, name: Optional[str] = None, enabled: bool = True):
        super().__init__(name)
        self.enabled = enabled

    async def can_handle(self, event: DomainEvent) -> bool:
        """Default implementation checks if handler is enabled."""
        return self.enabled

    def _get_event_type(self, event: DomainEvent) -> str:
        """Extract event type for logging and routing."""
        return event.__class__.__name__

    def _get_event_data(self, event: DomainEvent) -> Dict[str, Any]:
        """Extract relevant data from event for processing."""
        return {
            "event_type": self._get_event_type(event),
            "occurred_at": getattr(event, "occurred_at", None),
            "actor_admin_id": getattr(event, "actor_admin_id", None),
            "actor_org_user_id": getattr(event, "actor_org_user_id", None),
            "organization_id": getattr(event, "organization_id", None),
            "action": getattr(event, "action", None),
            "severity": getattr(event, "severity", None),
        }


class ConditionalEventHandler(BaseEventHandler):
    """Handler that processes events based on conditions."""

    def __init__(
        self,
        name: Optional[str] = None,
        enabled: bool = True,
        event_types: Optional[list[str]] = None,
        severities: Optional[list[Any]] = None,
        actions: Optional[list[Any]] = None,
    ):
        super().__init__(name, enabled)
        self.event_types = event_types or []
        self.severities = severities or []
        self.actions = actions or []

    async def can_handle(self, event: DomainEvent) -> bool:
        """Check if event matches configured conditions."""
        if not await super().can_handle(event):
            return False

        event_type = self._get_event_type(event)
        severity = getattr(event, "severity", None)
        action = getattr(event, "action", None)

        # Check event type filter
        if self.event_types and event_type not in self.event_types:
            return False

        # Check severity filter
        if self.severities and severity not in self.severities:
            return False

        # Check action filter
        if self.actions and action not in self.actions:
            return False

        return True
