from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel


def safe_isoformat(timestamp: Optional[datetime | str]) -> Optional[str]:
    """Safely convert datetime or string timestamp to ISO format string.

    Args:
        timestamp: datetime object or ISO string, or None

    Returns:
        ISO format string or None
    """
    if timestamp is None:
        return None
    if isinstance(timestamp, str):
        return timestamp
    if isinstance(timestamp, datetime):
        return timestamp.isoformat()
    return str(timestamp)


class LegacySuccessResponse(BaseModel):
    """Legacy success response wrapper to maintain backward compatibility."""

    success: bool = True
    message: str
    data: Optional[Any] = None
