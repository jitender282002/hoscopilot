"""Value objects for audit security domain."""
from enum import Enum


class SecurityEventType(str, Enum):
    """Types of security events."""
    LOGIN_SUCCESS = "login_success"
    LOGIN_FAILED = "login_failed"
    LOGOUT = "logout"
    PASSWORD_CHANGE = "password_change"
    ACCESS_DENIED = "access_denied"
    API_ACCESS = "api_access"
    SYSTEM_ALERT = "system_alert"
    USER_CREATED = "user_created"
    USER_DELETED = "user_deleted"
    USER_UPDATED = "user_updated"


class SeverityLevel(str, Enum):
    """Severity levels for security events."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    ERROR = "error"
