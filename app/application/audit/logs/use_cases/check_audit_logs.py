"""Use case for checking audit logs for security anomalies with comprehensive observability."""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, TypedDict, Callable

import opentelemetry.trace as trace
from opentelemetry.trace.span import Span
from opentelemetry.trace.status import Status, StatusCode
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.audit.logs.exceptions import (
    AuditLogCheckError,
    AuditLogValidationError,
    AuditLogTransientError,
)
from app.domain.enums.audit import AuditSeverityEnum, AuditActionEnum
from app.infrastructure.db.models.audit.log import AuditLogModel

# Constants for metrics and tracing
METRIC_PREFIX = "audit_log.check"
TRACE_PREFIX = "audit_logs.check"

# Default retry configuration
DEFAULT_RETRY_ATTEMPTS = 3
DEFAULT_RETRY_DELAY = 1.0  # seconds


class CheckResult(TypedDict):
    """Result of a single security check."""

    success: bool
    anomalies: List[Dict[str, Any]]
    metrics: Dict[str, Any]
    error: Optional[Exception]


class CheckType(str, Enum):
    """Types of security checks performed on audit logs."""

    FAILED_LOGINS = "failed_logins"
    PASSWORD_CHANGES = "password_changes"
    ROLE_CHANGES = "role_changes"
    CRITICAL_EVENTS = "critical_events"
    IP_PATTERNS = "ip_patterns"


class CheckConfig(BaseModel):
    """Configuration for audit log security checks."""

    check_minutes: int = Field(
        default=15,
        ge=1,
        le=1440,  # 24 hours
        description="Time window in minutes to check for anomalies",
    )
    failed_login_threshold: int = Field(
        default=10,
        ge=1,
        description="Number of failed login attempts to trigger an alert",
    )
    password_change_threshold: int = Field(
        default=3, ge=1, description="Number of password changes to trigger an alert"
    )
    role_change_threshold: int = Field(
        default=5, ge=1, description="Number of role changes to trigger an alert"
    )

    @field_validator("check_minutes")
    @classmethod
    def validate_check_minutes(cls, v):
        """Ensure check window is reasonable."""
        if v > 1440:  # 24 hours
            raise ValueError("Check window cannot exceed 24 hours")
        return v


class AnomalyResult(TypedDict):
    """Result of an anomaly check."""

    type: str
    severity: str
    count: int
    details: Dict[str, Any]
    timestamp: str


class CheckAuditLogsUseCase:
    """
    Use case for checking audit logs for security anomalies with comprehensive observability.

    Handles:
    - Multiple security checks on audit logs
    - Detailed error handling and logging
    - Performance monitoring
    - Metrics collection
    - Tracing and observability
    """

    def __init__(
        self,
        session: AsyncSession,
        logger: Any,
        tracer: Any,
        metrics_client: Any = None,
    ):
        self.session = session
        self.logger = logger
        self.tracer = tracer
        self.metrics_client = metrics_client
        self.check_start: Optional[datetime] = None
        self.check_config: Optional[CheckConfig] = None

    async def execute(self, config: Dict[str, Any]) -> dict[str, Any]:
        """
        Check audit logs for security anomalies with comprehensive observability.

        Args:
            config: Configuration dictionary with check parameters

        Returns:
            Dict with anomaly detection results and metadata

        Raises:
            AuditLogCheckError: If the check fails due to invalid input or system error
            AuditLogValidationError: If the input configuration is invalid
            AuditLogTransientError: If the check fails due to a temporary condition
        """
        self.check_start = datetime.now(timezone.utc)

        with self.tracer.start_as_current_span("audit_logs.security_check") as span:
            try:
                # 1. Validate and parse input with retry for transient errors
                self.check_config = await self._execute_with_retry(
                    lambda: self._validate_config(config, span),
                    "config_validation",
                    span,
                )

                # 2. Log start of check with trace context
                self._log_check_start(span)

                # 3. Initialize result structure with metadata
                result: Dict[str, Any] = {
                    "success": True,
                    "check_id": str(span.get_span_context().trace_id),
                    "check_minutes": self.check_config.check_minutes,
                    "check_start": self.check_start.isoformat(),
                    "total_anomalies": 0,
                    "severity_counts": {},
                    "anomalies": [],
                    "metrics": {},
                    "message": "",
                    "warnings": [],
                }

                # 4. Run all security checks in parallel with error isolation
                check_tasks = [
                    self._run_single_check(check_type, span) for check_type in CheckType
                ]

                # Wait for all checks to complete
                check_results = await asyncio.gather(
                    *check_tasks, return_exceptions=True
                )

                # 5. Process results from all checks
                anomalies: List[AnomalyResult] = []
                check_metrics: Dict[str, Any] = {}

                for i, check_type in enumerate(CheckType):
                    check_result = check_results[i]

                    if isinstance(check_result, Exception):
                        # Handle errors from individual checks
                        error_msg = (
                            f"{check_type.value} check failed: {str(check_result)}"
                        )
                        result["warnings"].append(error_msg)
                        self._log_check_error(check_type, check_result, span)
                        continue

                    # Add check metrics to results
                    check_metrics[check_type.value] = check_result["metrics"]

                    # Add anomalies if any were found
                    if check_result["anomalies"]:
                        anomalies.extend(check_result["anomalies"])

                # 6. Finalize results
                result["anomalies"] = anomalies
                result["total_anomalies"] = len(anomalies)
                result["severity_counts"] = self._count_by_severity(anomalies)
                result["metrics"] = check_metrics
                result["message"] = self._generate_result_message(result)

                # 7. Record metrics and logs
                self._record_check_metrics(result, span)
                self._log_check_result(result, span)

                return result

            except Exception as e:
                error_msg = f"Audit log check failed: {str(e)}"
                self.logger.critical(
                    error_msg,
                    extra={
                        "error": str(e),
                        "error_type": type(e).__name__,
                        "trace_id": span.get_span_context().trace_id
                        if "span" in locals()
                        else None,
                    },
                    exc_info=True,
                )

                # Record the error in the current span
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, error_msg))

                # Record critical failure in metrics
                self._record_error_metrics(e, span)

                # Re-raise with appropriate exception type
                if isinstance(e, (AuditLogValidationError, AuditLogTransientError)):
                    raise
                raise AuditLogCheckError(error_msg) from e

    async def _execute_with_retry(
        self,
        func: Callable,
        func_name: str,
        span: Span,
        attempts: int = DEFAULT_RETRY_ATTEMPTS,
        delay: float = DEFAULT_RETRY_DELAY,
    ) -> Any:
        """Execute a function with retry for transient errors."""
        for attempt in range(attempts):
            try:
                return await func()
            except AuditLogTransientError as e:
                # Log the error and retry
                self.logger.warning(
                    f"{func_name} failed (attempt {attempt+1}/{attempts}): {str(e)}",
                    extra={
                        "error": str(e),
                        "error_type": type(e).__name__,
                        "trace_id": span.get_span_context().trace_id,
                    },
                )
                await asyncio.sleep(delay)
        # If all retries fail, re-raise the last error
        raise

    async def _run_single_check(
        self, check_type: CheckType, parent_span: Span
    ) -> CheckResult:
        """Run a single security check with proper error handling and metrics."""
        with self.tracer.start_as_current_span(
            f"{TRACE_PREFIX}.{check_type.value}",
            context=trace.set_span_in_context(parent_span),
        ) as span:
            start_time = datetime.now(timezone.utc)

            try:
                # Set span attributes
                span.set_attributes(
                    {
                        f"{TRACE_PREFIX}.type": check_type.value,
                        f"{TRACE_PREFIX}.start_time": start_time.isoformat(),
                    }
                )

                # Execute the appropriate check
                if check_type == CheckType.FAILED_LOGINS:
                    anomalies = await self._check_failed_login_attempts(start_time)
                elif check_type == CheckType.PASSWORD_CHANGES:
                    anomalies = await self._check_password_changes(start_time)
                elif check_type == CheckType.ROLE_CHANGES:
                    anomalies = await self._check_role_changes(start_time)
                elif check_type == CheckType.CRITICAL_EVENTS:
                    anomalies = await self._check_critical_events(start_time)
                else:  # IP_PATTERNS
                    anomalies = await self._check_ip_patterns(start_time)

                # Calculate duration
                duration = (datetime.now(timezone.utc) - start_time).total_seconds()

                # Update span with results
                span.set_attributes(
                    {
                        f"{TRACE_PREFIX}.anomalies_found": len(anomalies),
                        f"{TRACE_PREFIX}.duration_seconds": duration,
                        f"{TRACE_PREFIX}.success": True,
                    }
                )

                # Record metrics for the check
                if self.metrics_client:
                    self.metrics_client.increment(
                        f"{METRIC_PREFIX}.{check_type.value}.completed",
                        tags={"status": "success"},
                    )
                    self.metrics_client.timing(
                        f"{METRIC_PREFIX}.{check_type.value}.duration_seconds",
                        value=duration,
                    )

                return {
                    "success": True,
                    "anomalies": anomalies,
                    "metrics": {
                        "anomalies_found": len(anomalies),
                        "duration_seconds": duration,
                        "status": "success",
                    },
                    "error": None,
                }

            except Exception as e:
                # Calculate duration even in case of error
                duration = (datetime.now(timezone.utc) - start_time).total_seconds()
                error_msg = f"{check_type.value} check failed: {str(e)}"

                # Log the error
                self.logger.error(
                    error_msg,
                    extra={
                        "check_type": check_type.value,
                        "error": str(e),
                        "error_type": type(e).__name__,
                        "trace_id": span.get_span_context().trace_id,
                        "duration_seconds": duration,
                    },
                    exc_info=True,
                )

                # Record the error in the span
                span.record_exception(e)
                span.set_status(Status(StatusCode.ERROR, error_msg))

                # Record error metrics
                if self.metrics_client:
                    self.metrics_client.increment(
                        f"{METRIC_PREFIX}.{check_type.value}.error",
                        tags={"error_type": type(e).__name__, "status": "error"},
                    )

                return {
                    "success": False,
                    "anomalies": [],
                    "metrics": {
                        "anomalies_found": 0,
                        "duration_seconds": duration,
                        "status": "error",
                        "error_type": type(e).__name__,
                    },
                    "error": e,
                }

    async def _check_failed_login_attempts(self, check_start: datetime) -> List[Dict]:
        """Check for high number of failed login attempts."""
        stmt = select(AuditLogModel).where(
            AuditLogModel.created_at >= check_start,
            AuditLogModel.action == AuditActionEnum.LOGIN_FAILED,
            AuditLogModel.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        failed_logins = result.scalars().all()

        anomalies = []

        # Check for >10 failed logins from same IP
        ip_counts = {}
        for log in failed_logins:
            ip = log.ip_address or "unknown"
            ip_counts[ip] = ip_counts.get(ip, 0) + 1

        for ip, count in ip_counts.items():
            if count > 10:
                anomalies.append(
                    {
                        "type": "high_failed_logins",
                        "severity": "warning",
                        "ip_address": ip,
                        "count": count,
                        "threshold": 10,
                        "message": f"High number of failed login attempts ({count}) from IP {ip}",
                    }
                )

        return anomalies

    async def _check_password_changes(self, check_start: datetime) -> List[Dict]:
        """Check for password changes from unusual locations."""
        stmt = select(AuditLogModel).where(
            AuditLogModel.created_at >= check_start,
            AuditLogModel.action == AuditActionEnum.PASSWORD_CHANGE,
            AuditLogModel.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        password_changes = result.scalars().all()

        anomalies = []

        # Check for password changes from multiple IPs for same user
        user_ip_counts = {}
        for log in password_changes:
            user_key = (
                f"admin_{log.actor_admin_id}"
                if log.actor_admin_id
                else f"user_{log.actor_org_user_id}"
            )
            ip = log.ip_address or "unknown"
            if user_key not in user_ip_counts:
                user_ip_counts[user_key] = set()
            user_ip_counts[user_key].add(ip)

        for user_key, ips in user_ip_counts.items():
            if len(ips) > 2:  # Password changes from more than 2 different IPs
                anomalies.append(
                    {
                        "type": "suspicious_password_change",
                        "severity": "warning",
                        "user": user_key,
                        "ip_addresses": list(ips),
                        "count": len(ips),
                        "threshold": 2,
                        "message": f"Password changes from multiple IPs ({len(ips)}) for user {user_key}",
                    }
                )

        return anomalies

    async def _check_role_changes(self, check_start: datetime) -> List[Dict]:
        """Check for multiple role changes."""
        stmt = select(AuditLogModel).where(
            AuditLogModel.created_at >= check_start,
            AuditLogModel.action == AuditActionEnum.ROLE_CHANGE,
            AuditLogModel.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        role_changes = result.scalars().all()

        anomalies = []

        # Check for >5 role changes in time window
        if len(role_changes) > 5:
            anomalies.append(
                {
                    "type": "high_role_changes",
                    "severity": "info",
                    "count": len(role_changes),
                    "threshold": 5,
                    "message": f"High number of role changes ({len(role_changes)}) detected",
                }
            )

        return anomalies

    async def _check_critical_events(self, check_start: datetime) -> List[Dict]:
        """Check for critical severity events."""
        stmt = select(AuditLogModel).where(
            AuditLogModel.created_at >= check_start,
            AuditLogModel.severity == AuditSeverityEnum.CRITICAL,
            AuditLogModel.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        critical_events = result.scalars().all()

        anomalies = []

        for event in critical_events:
            anomalies.append(
                {
                    "type": "critical_event",
                    "severity": "critical",
                    "event_id": event.id,
                    "action": event.action.value,
                    "target_type": event.target_type.value,
                    "target_id": event.target_id,
                    "actor_admin_id": event.actor_admin_id,
                    "actor_org_user_id": event.actor_org_user_id,
                    "ip_address": event.ip_address,
                    "message": f"Critical event: {event.action.value} on {event.target_type.value}:{event.target_id}",
                }
            )

        return anomalies

    async def _check_ip_patterns(self, check_start: datetime) -> List[Dict]:
        """Check for suspicious IP patterns."""
        stmt = select(AuditLogModel).where(
            AuditLogModel.created_at >= check_start, AuditLogModel.deleted_at.is_(None)
        )
        result = await self.session.execute(stmt)
        recent_logs = result.scalars().all()

        anomalies = []

        # Check for high activity from single IP
        ip_counts = {}
        for log in recent_logs:
            ip = log.ip_address or "unknown"
            ip_counts[ip] = ip_counts.get(ip, 0) + 1

        for ip, count in ip_counts.items():
            if count > 100:  # More than 100 actions from single IP
                anomalies.append(
                    {
                        "type": "high_ip_activity",
                        "severity": "warning",
                        "ip_address": ip,
                        "count": count,
                        "threshold": 100,
                        "message": f"High activity ({count} actions) from IP {ip}",
                    }
                )

        return anomalies

    def _count_by_severity(self, anomalies: List[Dict]) -> Dict[str, int]:
        """Count anomalies by severity level."""
        counts = {"info": 0, "warning": 0, "critical": 0}
        for anomaly in anomalies:
            severity = anomaly.get("severity", "info")
            if severity in counts:
                counts[severity] += 1
        return counts
