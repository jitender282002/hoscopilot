# Import order is important to avoid circular imports
# Import models that don't have dependencies first
from .admin_user import AdminUserModel
from .ai_agent_log import AIAgentLogModel
from .audit.log import AuditLogModel
from .audit.security_log import SecurityLogModel
from .auth.password_reset_token import PasswordResetToken
from .base import Base
from .dashboard_cache import DashboardCacheModel

# Import models with dependencies after their dependencies are defined
from .ehr_integrations.integration import EHRIntegrationModel
from .ehr_integrations.job_run import IntegrationJobRunModel
from .ehr_integrations.raw_data import EHRRawData
from .ehr_integrations.sync_job import EHRSyncJob
from .escalation_rule import EscalationRuleModel
from .export_history import ExportHistoryModel
from .notifications.event import NotificationEventModel
from .notifications.rule import NotificationRuleModel
from .org_users.invitation import Invitation

from .org_users.user import OrgUserModel
from .organization import OrganizationModel
from .permissions_catalog import PermissionsCatalog
from .system_setting import SystemSettingModel
from .user_dashboard_preferences import UserDashboardPreferencesModel
from .user_notification_preferences import UserNotificationPreferencesModel
from .custom_reports import CustomReportModel
from app.infrastructure.system.persistence.models import ContactSubmissionModel

# Aprima models
from .aprema import (
    AcuronReportModel,
    AppointmentReportAcuronModel,
    ChargeAnalysisAcuronModel,
    VisitExcellAcuronModel,
    ServiceSiteAcuronModel,
    PatientMedicationHistoryAcuronCleanModel,
    ProviderListAcuronCleanModel,
    WaitingListReportAcuronCleanModel,
)

__all__ = [
    "Base",
    "AdminUserModel",
    "OrganizationModel",
    "OrgUserModel",
    "AuditLogModel",
    "AuditLogModel",
    "SecurityLogModel",
    "PermissionsCatalog",
    "Invitation",
    "PasswordResetToken",
    "NotificationRuleModel",
    "EscalationRuleModel",
    "NotificationEventModel",
    "EHRIntegrationModel",
    "EHRSyncJob",
    "EHRRawData",
    "AIAgentLogModel",
    "DashboardCacheModel",
    "ExportHistoryModel",
    "SystemSettingModel",
    "IntegrationJobRunModel",
    "UserDashboardPreferencesModel",
    "UserNotificationPreferencesModel",
    "CustomReportModel",
    "ContactSubmissionModel",
    # Aprima models
    "AcuronReportModel",
    "AppointmentReportAcuronModel",
    "ChargeAnalysisAcuronModel",
    "VisitExcellAcuronModel",
    "ServiceSiteAcuronModel",
    "PatientMedicationHistoryAcuronCleanModel",
    "ProviderListAcuronCleanModel",
    "WaitingListReportAcuronCleanModel",
]
