"""Use case for getting comprehensive analytics."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

import opentelemetry.trace as trace
from sqlalchemy import func, and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.analytics.dto.response import (
    AnalyticsResponseDTO,
    UserAnalyticsDTO,
    AdminUserAnalyticsDTO,
    OrgUserAnalyticsDTO,
    OrganizationAnalyticsDTO,
    GeneralStatisticsDTO,
    AuditLogStatsDTO,
    SecurityLogStatsDTO,
    IntegrationStatsDTO,
    NotificationStatsDTO,
    UserRoleStatsDTO,
    UserStatusStatsDTO,
    OrganizationStatusStatsDTO,
)
from app.domain.admin_users.interfaces import AdminUserRepository
from app.domain.org_users.repository.interfaces import OrgUserRepository
from app.domain.organizations.interfaces import OrganizationRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.domain.enums import AdminRoleEnum, OrgUserRoleEnum, OrgUserStatusEnum, OrganizationStatusEnum
from app.infrastructure.db.models.admin_user import AdminUserModel
from app.infrastructure.db.models.org_users.user import OrgUserModel
from app.infrastructure.db.models.organization import OrganizationModel
from app.infrastructure.db.models.audit.log import AuditLogModel
from app.infrastructure.db.models.audit.security_log import SecurityLogModel
from app.infrastructure.db.models.notifications.notification import NotificationModel
from app.infrastructure.db.unit_of_work import get_current_session

tracer = trace.get_tracer(__name__)


class GetAnalyticsUseCase:
    """Use case for getting comprehensive analytics across the system."""

    def __init__(
        self,
        admin_user_repository: AdminUserRepository,
        org_user_repository: OrgUserRepository,
        organization_repository: OrganizationRepository,
        unit_of_work: UnitOfWork,
        logger: Any,
    ):
        self._admin_user_repository = admin_user_repository
        self._org_user_repository = org_user_repository
        self._organization_repository = organization_repository
        self._unit_of_work = unit_of_work
        self._logger = logger

    async def execute(self) -> AnalyticsResponseDTO:
        """Get comprehensive analytics."""
        with tracer.start_as_current_span("analytics.get") as span:
            try:
                async with self._unit_of_work:
                    # Get session for direct queries
                    session = get_current_session()
                    if not session:
                        raise RuntimeError("No active database session")

                    # Gather all analytics in parallel where possible
                    user_analytics = await self._get_user_analytics(session)
                    org_analytics = await self._get_organization_analytics(session)
                    general_stats = await self._get_general_statistics(session)

                    span.set_status(trace.Status(trace.StatusCode.OK))

                    self._logger.info(
                        "Retrieved comprehensive analytics",
                        extra={
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )

                    return AnalyticsResponseDTO(
                        users=user_analytics,
                        organizations=org_analytics,
                        statistics=general_stats,
                        generated_at=datetime.now(timezone.utc),
                    )

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self._logger.error(f"Failed to get analytics: {str(e)}", exc_info=True)
                raise

    async def _get_user_analytics(
        self, session: AsyncSession
    ) -> UserAnalyticsDTO:
        """Get user analytics."""
        now = datetime.now(timezone.utc)
        seven_days_ago = now - timedelta(days=7)

        # Admin users
        admin_total_stmt = select(func.count(AdminUserModel.id)).where(
            AdminUserModel.deleted_at.is_(None)
        )
        admin_active_stmt = select(func.count(AdminUserModel.id)).where(
            and_(
                AdminUserModel.deleted_at.is_(None),
                AdminUserModel.is_active == True,
            )
        )
        admin_inactive_stmt = select(func.count(AdminUserModel.id)).where(
            and_(
                AdminUserModel.deleted_at.is_(None),
                AdminUserModel.is_active == False,
            )
        )
        admin_recent_login_stmt = select(func.count(AdminUserModel.id)).where(
            and_(
                AdminUserModel.deleted_at.is_(None),
                AdminUserModel.last_login_at >= seven_days_ago,
            )
        )

        admin_total = await session.scalar(admin_total_stmt) or 0
        admin_active = await session.scalar(admin_active_stmt) or 0
        admin_inactive = admin_total - admin_active
        admin_recent_login = await session.scalar(admin_recent_login_stmt) or 0

        # Admin users by role
        admin_by_role: List[UserRoleStatsDTO] = []
        for role in AdminRoleEnum:
            role_stmt = select(func.count(AdminUserModel.id)).where(
                and_(
                    AdminUserModel.deleted_at.is_(None),
                    AdminUserModel.role == role,
                )
            )
            count = await session.scalar(role_stmt) or 0
            if count > 0:
                admin_by_role.append(UserRoleStatsDTO(role=role.value, count=count))

        admin_analytics = AdminUserAnalyticsDTO(
            total_count=admin_total,
            active_count=admin_active,
            inactive_count=admin_inactive,
            by_role=admin_by_role,
            recently_logged_in=admin_recent_login,
        )

        # Org users
        org_user_total_stmt = select(func.count(OrgUserModel.id)).where(
            OrgUserModel.deleted_at.is_(None)
        )
        org_user_active_stmt = select(func.count(OrgUserModel.id)).where(
            and_(
                OrgUserModel.deleted_at.is_(None),
                OrgUserModel.is_active == True,
            )
        )
        org_user_inactive_stmt = select(func.count(OrgUserModel.id)).where(
            and_(
                OrgUserModel.deleted_at.is_(None),
                OrgUserModel.is_active == False,
            )
        )
        org_user_recent_login_stmt = select(func.count(OrgUserModel.id)).where(
            and_(
                OrgUserModel.deleted_at.is_(None),
                OrgUserModel.last_login_at >= seven_days_ago,
            )
        )

        org_user_total = await session.scalar(org_user_total_stmt) or 0
        org_user_active = await session.scalar(org_user_active_stmt) or 0
        org_user_inactive = org_user_total - org_user_active
        org_user_recent_login = await session.scalar(org_user_recent_login_stmt) or 0

        # Org users by role
        org_by_role: List[UserRoleStatsDTO] = []
        for role in OrgUserRoleEnum:
            role_stmt = select(func.count(OrgUserModel.id)).where(
                and_(
                    OrgUserModel.deleted_at.is_(None),
                    OrgUserModel.role == role,
                )
            )
            count = await session.scalar(role_stmt) or 0
            if count > 0:
                org_by_role.append(UserRoleStatsDTO(role=role.value, count=count))

        # Org users by status
        org_by_status: List[UserStatusStatsDTO] = []
        for status in OrgUserStatusEnum:
            status_stmt = select(func.count(OrgUserModel.id)).where(
                and_(
                    OrgUserModel.deleted_at.is_(None),
                    OrgUserModel.status == status,
                )
            )
            count = await session.scalar(status_stmt) or 0
            if count > 0:
                org_by_status.append(
                    UserStatusStatsDTO(status=status.value, count=count)
                )

        org_user_analytics = OrgUserAnalyticsDTO(
            total_count=org_user_total,
            active_count=org_user_active,
            inactive_count=org_user_inactive,
            by_role=org_by_role,
            by_status=org_by_status,
            recently_logged_in=org_user_recent_login,
        )

        return UserAnalyticsDTO(
            admin_users=admin_analytics,
            org_users=org_user_analytics,
            total_users=admin_total + org_user_total,
            total_active_users=admin_active + org_user_active,
        )

    async def _get_organization_analytics(
        self, session: AsyncSession
    ) -> OrganizationAnalyticsDTO:
        """Get organization analytics."""
        now = datetime.now(timezone.utc)
        thirty_days_ago = now - timedelta(days=30)

        # Total organizations
        total_stmt = select(func.count(OrganizationModel.id)).where(
            OrganizationModel.deleted_at.is_(None)
        )
        active_stmt = select(func.count(OrganizationModel.id)).where(
            and_(
                OrganizationModel.deleted_at.is_(None),
                OrganizationModel.status == OrganizationStatusEnum.ACTIVE,
            )
        )
        recent_stmt = select(func.count(OrganizationModel.id)).where(
            and_(
                OrganizationModel.deleted_at.is_(None),
                OrganizationModel.created_at >= thirty_days_ago,
            )
        )

        total_count = await session.scalar(total_stmt) or 0
        active_count = await session.scalar(active_stmt) or 0
        recently_created = await session.scalar(recent_stmt) or 0

        # Organizations by status
        by_status: List[OrganizationStatusStatsDTO] = []
        for status in OrganizationStatusEnum:
            status_stmt = select(func.count(OrganizationModel.id)).where(
                and_(
                    OrganizationModel.deleted_at.is_(None),
                    OrganizationModel.status == status,
                )
            )
            count = await session.scalar(status_stmt) or 0
            if count > 0:
                by_status.append(
                    OrganizationStatusStatsDTO(status=status.value, count=count)
                )

        # Total users across all orgs
        total_users_stmt = select(func.count(OrgUserModel.id)).where(
            OrgUserModel.deleted_at.is_(None)
        )
        total_users = await session.scalar(total_users_stmt) or 0

        # Average users per org
        avg_users = total_users / total_count if total_count > 0 else 0.0

        return OrganizationAnalyticsDTO(
            total_count=total_count,
            active_count=active_count,
            by_status=by_status,
            total_users_across_orgs=total_users,
            avg_users_per_org=round(avg_users, 2),
            recently_created=recently_created,
        )

    async def _get_general_statistics(
        self, session: AsyncSession
    ) -> GeneralStatisticsDTO:
        """Get general system statistics."""
        now = datetime.now(timezone.utc)
        one_day_ago = now - timedelta(days=1)
        seven_days_ago = now - timedelta(days=7)
        thirty_days_ago = now - timedelta(days=30)

        # Audit logs
        audit_total_stmt = select(func.count(AuditLogModel.id))
        audit_24h_stmt = select(func.count(AuditLogModel.id)).where(
            AuditLogModel.created_at >= one_day_ago
        )
        audit_7d_stmt = select(func.count(AuditLogModel.id)).where(
            AuditLogModel.created_at >= seven_days_ago
        )
        audit_30d_stmt = select(func.count(AuditLogModel.id)).where(
            AuditLogModel.created_at >= thirty_days_ago
        )

        audit_total = await session.scalar(audit_total_stmt) or 0
        audit_24h = await session.scalar(audit_24h_stmt) or 0
        audit_7d = await session.scalar(audit_7d_stmt) or 0
        audit_30d = await session.scalar(audit_30d_stmt) or 0

        # Audit logs by action
        audit_by_action_stmt = select(
            AuditLogModel.action, func.count(AuditLogModel.id)
        ).group_by(AuditLogModel.action)
        audit_by_action_result = await session.execute(audit_by_action_stmt)
        audit_by_action = {
            action: count
            for action, count in audit_by_action_result.all()
        }

        # Audit logs by severity (if column exists)
        audit_by_severity = {}
        try:
            # Use savepoint to isolate this query in case it fails
            async with session.begin_nested():
                audit_by_severity_stmt = select(
                    AuditLogModel.severity, func.count(AuditLogModel.id)
                ).where(AuditLogModel.severity.isnot(None)).group_by(AuditLogModel.severity)
                audit_by_severity_result = await session.execute(audit_by_severity_stmt)
                audit_by_severity = {
                    severity: count
                    for severity, count in audit_by_severity_result.all()
                    if severity
                }
        except Exception as e:
            # Severity column doesn't exist in database, skip it
            # Savepoint will be rolled back automatically, main transaction continues
            self._logger.warning(f"Severity column not available in audit_logs: {e}")

        audit_stats = AuditLogStatsDTO(
            total_logs=audit_total,
            logs_last_24h=audit_24h,
            logs_last_7d=audit_7d,
            logs_last_30d=audit_30d,
            by_action=audit_by_action,
            by_severity=audit_by_severity,
        )

        # Security logs (if table exists)
        security_total = 0
        security_24h = 0
        security_7d = 0
        security_30d = 0
        security_by_type = {}
        
        try:
            async with session.begin_nested():
                security_total_stmt = select(func.count(SecurityLogModel.id))
                security_24h_stmt = select(func.count(SecurityLogModel.id)).where(
                    SecurityLogModel.created_at >= one_day_ago
                )
                security_7d_stmt = select(func.count(SecurityLogModel.id)).where(
                    SecurityLogModel.created_at >= seven_days_ago
                )
                security_30d_stmt = select(func.count(SecurityLogModel.id)).where(
                    SecurityLogModel.created_at >= thirty_days_ago
                )

                security_total = await session.scalar(security_total_stmt) or 0
                security_24h = await session.scalar(security_24h_stmt) or 0
                security_7d = await session.scalar(security_7d_stmt) or 0
                security_30d = await session.scalar(security_30d_stmt) or 0

                # Security logs by event type
                security_by_type_stmt = select(
                    SecurityLogModel.event_type, func.count(SecurityLogModel.id)
                ).group_by(SecurityLogModel.event_type)
                security_by_type_result = await session.execute(security_by_type_stmt)
                security_by_type = {
                    event_type: count
                    for event_type, count in security_by_type_result.all()
                }
        except Exception as e:
            # Security logs table doesn't exist, skip it
            self._logger.warning(f"Security logs table not available: {e}")

        security_stats = SecurityLogStatsDTO(
            total_logs=security_total,
            logs_last_24h=security_24h,
            logs_last_7d=security_7d,
            logs_last_30d=security_30d,
            by_event_type=security_by_type,
        )

        # EHR Integrations (if table exists)
        integration_total = 0
        integration_active = 0
        integration_recent = 0
        integration_by_status = {}
        
        try:
            from app.infrastructure.db.models.ehr_integrations.integration import (
                EHRIntegrationModel,
            )
            from app.domain.enums import EHRIntegrationStatusEnum

            async with session.begin_nested():
                integration_total_stmt = select(func.count(EHRIntegrationModel.id)).where(
                    EHRIntegrationModel.deleted_at.is_(None)
                )
                integration_total = await session.scalar(integration_total_stmt) or 0

                # Active integrations (is_active = True)
                integration_active_stmt = select(func.count(EHRIntegrationModel.id)).where(
                    and_(
                        EHRIntegrationModel.deleted_at.is_(None),
                        EHRIntegrationModel.is_active == True,
                    )
                )
                integration_active = await session.scalar(integration_active_stmt) or 0

                # Recently synced (last 24h)
                integration_recent_stmt = select(func.count(EHRIntegrationModel.id)).where(
                    and_(
                        EHRIntegrationModel.deleted_at.is_(None),
                        EHRIntegrationModel.last_sync_at.isnot(None),
                        EHRIntegrationModel.last_sync_at >= one_day_ago,
                    )
                )
                integration_recent = await session.scalar(integration_recent_stmt) or 0

                # By status
                integration_by_status_stmt = select(
                    EHRIntegrationModel.status, func.count(EHRIntegrationModel.id)
                ).where(
                    EHRIntegrationModel.deleted_at.is_(None)
                ).group_by(EHRIntegrationModel.status)
                integration_by_status_result = await session.execute(integration_by_status_stmt)
                integration_by_status = {
                    str(status.value) if hasattr(status, 'value') else str(status): count
                    for status, count in integration_by_status_result.all()
                    if status is not None
                }

            integration_stats = IntegrationStatsDTO(
                total_integrations=integration_total,
                active_integrations=integration_active,
                by_status=integration_by_status,
                recently_synced=integration_recent,
            )
        except (ImportError, Exception) as e:
            # Fallback if EHR integration model/table not available
            self._logger.warning(f"EHR integrations table not available: {e}")
            integration_stats = IntegrationStatsDTO(
                total_integrations=0,
                active_integrations=0,
                by_status={},
                recently_synced=0,
            )

        # Notifications (if table exists)
        notification_total = 0
        notification_24h = 0
        notification_7d = 0
        notification_by_type = {}
        
        try:
            async with session.begin_nested():
                notification_total_stmt = select(func.count(NotificationModel.id))
                notification_24h_stmt = select(func.count(NotificationModel.id)).where(
                    NotificationModel.created_at >= one_day_ago
                )
                notification_7d_stmt = select(func.count(NotificationModel.id)).where(
                    NotificationModel.created_at >= seven_days_ago
                )

                notification_total = await session.scalar(notification_total_stmt) or 0
                notification_24h = await session.scalar(notification_24h_stmt) or 0
                notification_7d = await session.scalar(notification_7d_stmt) or 0

                # Notifications by type
                notification_by_type_stmt = select(
                    NotificationModel.notification_type, func.count(NotificationModel.id)
                ).group_by(NotificationModel.notification_type)
                notification_by_type_result = await session.execute(notification_by_type_stmt)
                notification_by_type = {
                    ntype: count
                    for ntype, count in notification_by_type_result.all()
                }
        except Exception as e:
            # Notifications table doesn't exist, skip it
            self._logger.warning(f"Notifications table not available: {e}")

        notification_stats = NotificationStatsDTO(
            total_notifications=notification_total,
            notifications_last_24h=notification_24h,
            notifications_last_7d=notification_7d,
            by_type=notification_by_type,
        )

        return GeneralStatisticsDTO(
            audit_logs=audit_stats,
            security_logs=security_stats,
            integrations=integration_stats,
            notifications=notification_stats,
        )

