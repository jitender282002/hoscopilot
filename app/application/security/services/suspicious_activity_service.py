"""Suspicious Activity Detection Service."""
import logging
import re
from datetime import timedelta
from typing import Optional, Dict, Any

from app.domain.security_logs.entities import SecurityLog as SecurityEvent, SecurityEventType as EventType
from app.domain.enums.audit import AuditSeverityEnum as EventSeverity
from dependency_injector.wiring import inject, Provide
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.security.interfaces import ISecurityLogRepository
from app.core.config import Settings

logger = logging.getLogger(__name__)


class SuspiciousActivityService:
    """Service for detecting and handling suspicious activities."""

    def __init__(
        self,
        security_log_repo: ISecurityLogRepository,
        settings: Settings,
        db_session: AsyncSession,
    ) -> None:
        """Initialize the suspicious activity service.

        Args:
            security_log_repo: Repository for security logs
            settings: Application settings
            db_session: Database session
        """
        self._security_log_repo = security_log_repo
        self._settings = settings
        self._db_session = db_session

        # Suspicious patterns for login attempts
        self._suspicious_patterns = [
            (r'admin\s*[\'"]?\s*(or|and)\s*\d+\s*=\s*\d+', "SQL Injection attempt"),
            (r"<script[^>]*>.*<\/script>", "XSS attempt"),
            (
                r"\b(select|insert|update|delete|drop|--|#|\/\*|\*\/|xp_)\b",
                "SQL Injection keywords",
            ),
        ]

        # Rate limiting configuration
        self._login_attempts_limit = settings.SECURITY_LOGIN_ATTEMPTS_LIMIT or 5
        self._login_time_window = timedelta(
            minutes=settings.SECURITY_LOGIN_TIME_WINDOW_MINUTES or 15
        )

        # IP reputation thresholds
        self._suspicious_ip_attempts = settings.SECURITY_SUSPICIOUS_IP_ATTEMPTS or 10
        self._ip_block_duration = timedelta(
            minutes=settings.SECURITY_IP_BLOCK_DURATION_MINUTES or 60
        )

    async def check_suspicious_login_attempt(
        self,
        username: str,
        ip_address: str,
        user_agent: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Check if a login attempt is suspicious.

        Args:
            username: The username being used to log in
            ip_address: The IP address of the login attempt
            user_agent: The user agent string

        Returns:
            Dict containing 'is_suspicious' flag and details if suspicious
        """
        # Check for suspicious patterns in username
        for pattern, description in self._suspicious_patterns:
            if re.search(pattern, username, re.IGNORECASE):
                await self._log_suspicious_activity(
                    event_type=EventType.LOGIN_ATTEMPT,
                    user_id=None,
                    username=username,
                    ip_address=ip_address,
                    user_agent=user_agent,
                    details={
                        "reason": f"Suspicious pattern in username: {description}",
                        "pattern": pattern,
                    },
                    severity=EventSeverity.CRITICAL,
                )
                return {
                    "is_suspicious": True,
                    "reason": "suspicious_pattern",
                    "message": "Suspicious login attempt detected",
                }

        # Check rate limiting
        recent_attempts = await self._security_log_repo.get_recent_login_attempts(
            username=username,
            time_window=self._login_time_window,
        )

        if len(recent_attempts) >= self._login_attempts_limit:
            await self._log_suspicious_activity(
                event_type=EventType.RATE_LIMIT_EXCEEDED,
                user_id=None,
                username=username,
                ip_address=ip_address,
                user_agent=user_agent,
                details={
                    "attempts": len(recent_attempts),
                    "time_window_minutes": self._login_time_window.total_seconds() / 60,
                },
                severity=EventSeverity.WARNING,
            )
            return {
                "is_suspicious": True,
                "reason": "rate_limit_exceeded",
                "message": "Too many login attempts. Please try again later.",
            }

        # Check for suspicious IP activity
        ip_attempts = await self._security_log_repo.get_recent_ip_attempts(
            ip_address=ip_address,
            time_window=timedelta(hours=1),
        )

        if len(ip_attempts) >= self._suspicious_ip_attempts:
            await self._log_suspicious_activity(
                event_type=EventType.SUSPICIOUS_IP,
                user_id=None,
                username=username,
                ip_address=ip_address,
                user_agent=user_agent,
                details={
                    "attempts": len(ip_attempts),
                    "time_window_minutes": 60,
                },
                severity=EventSeverity.CRITICAL,
            )
            return {
                "is_suspicious": True,
                "reason": "suspicious_ip_activity",
                "message": "Suspicious activity detected from this IP address.",
            }

        return {"is_suspicious": False}

    async def _log_suspicious_activity(
        self,
        event_type: EventType,
        user_id: Optional[int],
        username: str,
        ip_address: str,
        user_agent: Optional[str],
        details: Dict[str, Any],
        severity: EventSeverity = EventSeverity.WARNING,
    ) -> None:
        """Log a suspicious activity event.

        Args:
            event_type: Type of the security event
            user_id: ID of the affected user (if any)
            username: Username associated with the event
            ip_address: IP address of the request
            user_agent: User agent string
            details: Additional event details
            severity: Severity level of the event
        """
        event = SecurityEvent(
            event_type=event_type,
            user_id=str(user_id) if user_id else None,
            username=username,
            ip_address=ip_address,
            user_agent=user_agent,
            details=details,
            severity=severity,
            status="detected",
        )

        try:
            await self._security_log_repo.create(event)
            await self._db_session.commit()
        except Exception as e:
            logger.error(f"Failed to log security event: {e}", exc_info=True)
            await self._db_session.rollback()

    @classmethod
    @inject
    def create(
        cls,
        security_log_repo: ISecurityLogRepository = Provide["security_log_repository"],
        settings: Settings = Provide["settings"],
        db_session: AsyncSession = Provide["db_session"],
    ) -> "SuspiciousActivityService":
        """Create an instance of the service using dependency injection.

        Args:
            security_log_repo: Injected security log repository
            settings: Injected application settings
            db_session: Injected database session

        Returns:
            An instance of SuspiciousActivityService
        """
        return cls(
            security_log_repo=security_log_repo,
            settings=settings,
            db_session=db_session,
        )
