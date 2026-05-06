from __future__ import annotations

from datetime import datetime, timezone


class TimestampMixin:
    created_at: datetime
    updated_at: datetime

    def touch(self) -> None:
        """Update modification timestamp"""
        self.updated_at = datetime.now(timezone.utc)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)
