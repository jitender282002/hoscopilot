"""Audit Security service."""
from __future__ import annotations

from typing import Any


class AuditSecurityService:
    """Audit Security service providing a unified interface for security audit operations."""

    def __init__(
        self,
        create_log: Any,
        get_log: Any,
        list_logs: Any,
        track_event: Any,
        get_events: Any,
        cleanup_old_logs: Any,
        logger: Any,
    ):
        self.create_log = create_log
        self.get_log = get_log
        self.list_logs = list_logs
        self.track_event = track_event
        self.get_events = get_events
        self.cleanup_old_logs = cleanup_old_logs
        self.logger = logger
