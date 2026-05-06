"""Value objects for dashboard cache domain."""
from enum import Enum

class CacheType(str, Enum):
    """Types of cache entries."""
    WIDGET = "widget"
    REPORT = "report"
    API_RESPONSE = "api_response"
    SYSTEM = "system"
    USER_PREFERENCE = "user_preference"

class CacheStatus(str, Enum):
    """Status of cache entries."""
    ACTIVE = "active"
    EXPIRED = "expired"
    INVALID = "invalid"
    PENDING = "pending"
