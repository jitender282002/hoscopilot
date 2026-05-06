from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums.audit import AuditSeverityEnum, AuditActionEnum
from app.infrastructure.db.models.audit_log import AuditLogModel


class CheckAuditLogsUseCase:
    """Use case for checking audit logs for security anomalies."""

    def __init__(self, session: AsyncSession):
        self.session: AsyncSession = session

    async def execute(self, check_minutes: int = 15) -> dict[str, Any]:
        """
        Check audit logs for security anomalies.

        Args:
            check_minutes: Time window in minutes to check for anomalies.

        Returns:
            Dict with anomaly detection results.
        """
        check_start = datetime.now(timezone.utc) - timedelta(minutes=check_minutes)

        logger.info(f"Checking audit logs for anomalies since {check_start}")

        anomalies = []

        try:
            # Check 1: High number of failed login attempts
            failed_login_anomalies = await self._check_failed_login_attempts(
                check_start
            )
            anomalies.extend(failed_login_anomalies)

            # Check 2: Password changes from unusual IP addresses
            password_change_anomalies = await self._check_password_changes(check_start)
            anomalies.extend(password_change_anomalies)

            # Check 3: Multiple user role changes
            role_change_anomalies = await self._check_role_changes(check_start)
            anomalies.extend(role_change_anomalies)

            # Check 4: High severity events
            critical_events = await self._check_critical_events(check_start)
            anomalies.extend(critical_events)

            # Check 5: Suspicious IP patterns
            ip_anomalies = await self._check_ip_patterns(check_start)
            anomalies.extend(ip_anomalies)

            total_anomalies = len(anomalies)
            severity_counts = self._count_by_severity(anomalies)

            result = {
                "success": True,
                "check_minutes": check_minutes,
                "check_start": check_start.isoformat(),
                "total_anomalies": total_anomalies,
                "severity_counts": severity_counts,
                "anomalies": anomalies,
                "message": f"Found {total_anomalies} anomalies in the last {check_minutes} minutes",
            }

            if total_anomalies > 0:
                logger.warning(f"Security anomalies detected: {total_anomalies}")
            else:
                logger.info("No security anomalies detected")

            return result

        except Exception as e:
            logger.error(f"Failed to check audit logs: {e}")
            return {
                "success": False,
                "check_minutes": check_minutes,
                "check_start": check_start.isoformat(),
                "total_anomalies": 0,
                "error": str(e),
                "message": "Failed to check audit logs for anomalies",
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
