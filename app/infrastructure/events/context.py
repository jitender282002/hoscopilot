"""Event context and result data classes for event handling."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional

from sqlalchemy.ext.asyncio import AsyncSession


class EventStatus(Enum):
    """Event processing status."""

    PENDING = "pending"
    PROCESSING = "processing"
    SUCCESS = "success"
    FAILED = "failed"
    RETRY = "retry"


@dataclass
class EventContext:
    """Context information for event processing."""

    session: AsyncSession
    event_id: str
    correlation_id: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3
    metadata: Dict[str, Any] = field(default_factory=dict)
    started_at: datetime = field(default_factory=datetime.utcnow)

    def should_retry(self) -> bool:
        """Check if event should be retried."""
        return self.retry_count < self.max_retries

    def increment_retry(self) -> EventContext:
        """Create new context with incremented retry count."""
        return EventContext(
            session=self.session,
            event_id=self.event_id,
            correlation_id=self.correlation_id,
            retry_count=self.retry_count + 1,
            max_retries=self.max_retries,
            metadata=self.metadata.copy(),
            started_at=self.started_at,
        )


@dataclass
class EventResult:
    """Result of event processing."""

    status: EventStatus
    handler_name: str
    message: Optional[str] = None
    error: Optional[Exception] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    processing_time_ms: Optional[float] = None
    retry_after_seconds: Optional[int] = None

    @classmethod
    def success(cls, handler_name: str, **kwargs) -> EventResult:
        """Create successful result."""
        return cls(status=EventStatus.SUCCESS, handler_name=handler_name, **kwargs)

    @classmethod
    def failure(cls, handler_name: str, error: Exception, **kwargs) -> EventResult:
        """Create failure result."""
        # Extract message from kwargs if present, otherwise use error message
        message = kwargs.pop("message", str(error))
        return cls(
            status=EventStatus.FAILED,
            handler_name=handler_name,
            error=error,
            message=message,
            **kwargs,
        )

    @classmethod
    def retry(
        cls, handler_name: str, error: Exception, retry_after: int = 60, **kwargs
    ) -> EventResult:
        """Create retry result."""
        return cls(
            status=EventStatus.RETRY,
            handler_name=handler_name,
            error=error,
            message=str(error),
            retry_after_seconds=retry_after,
            **kwargs,
        )


@dataclass
class EventSummary:
    """Summary of event processing across all handlers."""

    event_id: str
    total_handlers: int
    successful_handlers: int
    failed_handlers: int
    retried_handlers: int
    processing_time_ms: float
    results: list[EventResult] = field(default_factory=list)

    @property
    def is_success(self) -> bool:
        """Check if event processing was overall successful."""
        return self.failed_handlers == 0 and self.retried_handlers == 0

    @property
    def has_failures(self) -> bool:
        """Check if any handlers failed."""
        return self.failed_handlers > 0

    @property
    def has_retries(self) -> bool:
        """Check if any handlers need retry."""
        return self.retried_handlers > 0
