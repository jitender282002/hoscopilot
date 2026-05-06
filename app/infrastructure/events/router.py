"""Event router that coordinates event handlers and manages event flow."""

from __future__ import annotations

import asyncio
import logging
import uuid
from typing import Any, Dict, List, Optional

from app.domain.shared.events import DomainEvent
from app.infrastructure.events.context import EventContext, EventResult, EventSummary
from app.infrastructure.events.handlers.base import EventHandler
from app.infrastructure.events.handlers.metrics import MetricsEventHandler

logger = logging.getLogger(__name__)


class EventRouter:
    """Routes events to appropriate handlers and manages execution."""

    def __init__(self, handlers: List[EventHandler] | None = None):
        self.handlers = handlers or []
        self._metrics_handler: Optional[MetricsEventHandler] = None

    def add_handler(self, handler: EventHandler) -> None:
        """Add an event handler."""
        self.handlers.append(handler)

        # Track metrics handler if added
        if isinstance(handler, MetricsEventHandler):
            self._metrics_handler = handler

    def remove_handler(self, handler: EventHandler) -> None:
        """Remove an event handler."""
        if handler in self.handlers:
            self.handlers.remove(handler)

            # Clear metrics handler reference if removed
            if isinstance(handler, MetricsEventHandler):
                self._metrics_handler = None

    async def route_event(
        self, event: DomainEvent, session: Any, correlation_id: Optional[str] = None
    ) -> EventSummary:
        """Route event to all applicable handlers."""
        event_id = str(uuid.uuid4())
        correlation_id = correlation_id or event_id

        # Create event context
        context = EventContext(
            session=session, event_id=event_id, correlation_id=correlation_id
        )

        # Find applicable handlers
        applicable_handlers = []
        for handler in self.handlers:
            try:
                if await handler.can_handle(event):
                    applicable_handlers.append(handler)
            except Exception as e:
                logger.error(
                    f"Error checking if handler can process event {event_id}: {str(e)}"
                )

        if not applicable_handlers:
            logger.info(
                f"No handlers found for event {event_id}: {event.__class__.__name__}"
            )
            return EventSummary(
                event_id=event_id,
                total_handlers=0,
                successful_handlers=0,
                failed_handlers=0,
                retried_handlers=0,
                processing_time_ms=0.0,
                results=[],
            )

        # Execute handlers concurrently
        start_time = asyncio.get_event_loop().time()
        results = await self._execute_handlers_concurrently(
            event, context, applicable_handlers
        )
        processing_time_ms = (asyncio.get_event_loop().time() - start_time) * 1000

        # Update metrics if metrics handler is available
        if self._metrics_handler:
            event_type = event.__class__.__name__
            self._metrics_handler.update_event_processing_time(
                event_type, processing_time_ms
            )

            # Record individual handler results
            for result in results:
                self._metrics_handler.record_handler_result(result.handler_name, result)

        # Create summary
        successful_handlers = sum(1 for r in results if r.status.value == "success")
        failed_handlers = sum(1 for r in results if r.status.value == "failed")
        retried_handlers = sum(1 for r in results if r.status.value == "retry")

        summary = EventSummary(
            event_id=event_id,
            total_handlers=len(applicable_handlers),
            successful_handlers=successful_handlers,
            failed_handlers=failed_handlers,
            retried_handlers=retried_handlers,
            processing_time_ms=processing_time_ms,
            results=results,
        )

        # Log summary
        if summary.is_success:
            logger.info(
                f"Event {event_id} processed successfully by {successful_handlers} handlers "
                f"in {processing_time_ms:.2f}ms"
            )
        else:
            logger.warning(
                f"Event {event_id} had issues: {failed_handlers} failed, "
                f"{retried_handlers} retried, {successful_handlers} succeeded"
            )

        return summary

    async def _execute_handlers_concurrently(
        self, event: DomainEvent, context: EventContext, handlers: List[EventHandler]
    ) -> List[EventResult]:
        """Execute handlers concurrently and collect results."""
        tasks = []

        for handler in handlers:
            task = asyncio.create_task(
                self._execute_handler_safely(handler, event, context)
            )
            tasks.append(task)

        # Wait for all handlers to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Process results and handle exceptions
        processed_results = []
        for i, result in enumerate(results):
            handler_name = handlers[i].name

            if isinstance(result, Exception):
                logger.error(f"Handler {handler_name} raised exception: {str(result)}")
                processed_results.append(
                    EventResult.failure(
                        handler_name=handler_name,
                        error=result,
                        message=f"Handler raised exception: {str(result)}",
                    )
                )
            elif isinstance(result, EventResult):
                processed_results.append(result)
            else:
                logger.error(
                    f"Handler {handler_name} returned invalid result: {result}"
                )
                processed_results.append(
                    EventResult.failure(
                        handler_name=handler_name,
                        error=Exception("Invalid result type"),
                        message="Handler returned invalid result type",
                    )
                )

        return processed_results

    async def _execute_handler_safely(
        self, handler: EventHandler, event: DomainEvent, context: EventContext
    ) -> EventResult:
        """Execute handler safely with error handling."""
        try:
            return await handler._safe_handle(event, context)
        except Exception as e:
            logger.error(
                f"Unexpected error in handler {handler.name}: {str(e)}", exc_info=True
            )
            return EventResult.failure(
                handler_name=handler.name,
                error=e,
                message=f"Unexpected handler error: {str(e)}",
            )

    def get_handler_count(self) -> int:
        """Get total number of registered handlers."""
        return len(self.handlers)

    def get_handler_names(self) -> List[str]:
        """Get names of all registered handlers."""
        return [handler.name for handler in self.handlers]

    def get_metrics(self) -> Optional[Dict[str, Any]]:
        """Get metrics from metrics handler if available."""
        if self._metrics_handler:
            return self._metrics_handler.get_metrics()
        return None

    def reset_metrics(self) -> None:
        """Reset metrics if metrics handler is available."""
        if self._metrics_handler:
            self._metrics_handler.reset_metrics()
