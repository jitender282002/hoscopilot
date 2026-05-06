"""Metrics event handler for tracking event publishing metrics."""

from __future__ import annotations

import logging
import time
from collections import defaultdict, Counter
from typing import Any, Dict, Optional

from app.domain.shared.events import DomainEvent
from app.infrastructure.events.context import EventContext, EventResult
from app.infrastructure.events.handlers.base import BaseEventHandler

logger = logging.getLogger(__name__)


class EventMetrics:
    """Event metrics collection."""

    def __init__(self):
        self.reset()

    def reset(self):
        """Reset all metrics."""
        self.events_processed = 0
        self.events_failed = 0
        self.events_retried = 0
        self.handler_results = defaultdict(list)
        self.event_types = Counter()
        self.processing_times = []
        self.start_time = time.time()

    def record_event_processed(self, event_type: str, processing_time_ms: float):
        """Record successful event processing."""
        self.events_processed += 1
        self.event_types[event_type] += 1
        self.processing_times.append(processing_time_ms)

    def record_event_failed(self, event_type: str):
        """Record failed event processing."""
        self.events_failed += 1
        self.event_types[f"{event_type}_failed"] += 1

    def record_event_retried(self, event_type: str):
        """Record event retry."""
        self.events_retried += 1
        self.event_types[f"{event_type}_retried"] += 1

    def record_handler_result(self, handler_name: str, result: EventResult):
        """Record handler-specific result."""
        self.handler_results[handler_name].append(result)

    def get_summary(self) -> Dict[str, Any]:
        """Get metrics summary."""
        uptime_seconds = time.time() - self.start_time

        avg_processing_time = (
            sum(self.processing_times) / len(self.processing_times)
            if self.processing_times
            else 0
        )

        return {
            "uptime_seconds": uptime_seconds,
            "events_processed": self.events_processed,
            "events_failed": self.events_failed,
            "events_retried": self.events_retried,
            "success_rate": (
                (self.events_processed / (self.events_processed + self.events_failed))
                if (self.events_processed + self.events_failed) > 0
                else 1.0
            ),
            "avg_processing_time_ms": avg_processing_time,
            "event_types": dict(self.event_types),
            "handler_stats": self._get_handler_stats(),
            "events_per_second": self.events_processed / uptime_seconds
            if uptime_seconds > 0
            else 0,
        }

    def _get_handler_stats(self) -> Dict[str, Any]:
        """Get handler-specific statistics."""
        stats = {}

        for handler_name, results in self.handler_results.items():
            if not results:
                continue

            success_count = sum(1 for r in results if r.status.value == "success")
            failure_count = sum(1 for r in results if r.status.value == "failed")
            retry_count = sum(1 for r in results if r.status.value == "retry")

            total_time = sum(r.processing_time_ms or 0 for r in results)
            avg_time = total_time / len(results) if results else 0

            stats[handler_name] = {
                "total_processed": len(results),
                "success_count": success_count,
                "failure_count": failure_count,
                "retry_count": retry_count,
                "success_rate": success_count / len(results) if results else 1.0,
                "avg_processing_time_ms": avg_time,
            }

        return stats


class MetricsEventHandler(BaseEventHandler):
    """Event handler that tracks publishing metrics."""

    def __init__(self, metrics_store: Optional[EventMetrics] = None, **kwargs):
        super().__init__(name="MetricsEventHandler", **kwargs)
        self._metrics = metrics_store or EventMetrics()

    async def can_handle(self, event: DomainEvent) -> bool:
        """Metrics handler can handle all events."""
        return await super().can_handle(event)

    async def handle(self, event: DomainEvent, context: EventContext) -> EventResult:
        """Handle event by recording metrics."""
        try:
            event_type = self._get_event_type(event)

            # Record basic event metrics
            self._metrics.record_event_processed(
                event_type, 0
            )  # Time will be updated later

            return EventResult.success(
                handler_name=self.name,
                message="Event metrics recorded",
                metadata={"event_type": event_type, "event_id": context.event_id},
            )

        except Exception as e:
            return EventResult.failure(
                handler_name=self.name,
                error=e,
                message=f"Failed to record metrics: {str(e)}",
            )

    def get_metrics(self) -> Dict[str, Any]:
        """Get current metrics."""
        return self._metrics.get_summary()

    def reset_metrics(self):
        """Reset all metrics."""
        self._metrics.reset()

    def record_handler_result(self, handler_name: str, result: EventResult):
        """Record handler result for metrics."""
        self._metrics.record_handler_result(handler_name, result)

    def update_event_processing_time(self, event_type: str, processing_time_ms: float):
        """Update processing time for an event."""
        # Remove the last entry (which was 0) and add the actual time
        if self._metrics.processing_times:
            self._metrics.processing_times.pop()
        self._metrics.record_event_processed(event_type, processing_time_ms)
