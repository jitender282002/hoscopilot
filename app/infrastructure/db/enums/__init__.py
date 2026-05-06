from typing import Type

from sqlalchemy.dialects.postgresql import ENUM

from app.domain.enums import (
    BaseEnum,
    AdminRoleEnum,
    AuditActionEnum,
    AuditSeverityEnum,
    AuditTargetTypeEnum,
    EHRSyncStatusEnum,
    OrganizationStatusEnum,
    EHRIntegrationStatusEnum,
    NotificationTypeEnum,
    NotificationEventTypeEnum,
    NotificationSeverityEnum,
    NotificationTargetTypeEnum,
    NotificationStatusEnum,
    OrgUserStatusEnum,
    OrgUserRoleEnum,
    OrgUserPermissionEnum,
    DeletePermissionEnum,
)


def create_sqlalchemy_enum(enum_class: Type[BaseEnum], enum_name: str):
    """Helper to create SQLAlchemy Enum from Python enum class with DB enum name."""
    return ENUM(
        enum_class,
        values=enum_class.__members__,
        values_callable=lambda x: [e.value for e in x],
        name=enum_name,
        native_enum=True,
        validate_strings=True,
        create_type=True,
    )


admin_role_enum = create_sqlalchemy_enum(AdminRoleEnum, "admin_role_enum")
audit_action_enum = create_sqlalchemy_enum(AuditActionEnum, "audit_action_enum")
audit_severity_enum = create_sqlalchemy_enum(AuditSeverityEnum, "audit_severity_enum")
audit_target_type_enum = create_sqlalchemy_enum(
    AuditTargetTypeEnum, "audit_target_type_enum"
)
ehr_sync_status_enum = create_sqlalchemy_enum(EHRSyncStatusEnum, "ehr_sync_status_enum")
ehr_integration_status_enum = create_sqlalchemy_enum(
    EHRIntegrationStatusEnum, "ehr_integration_status_enum"
)
notification_type_enum = create_sqlalchemy_enum(
    NotificationTypeEnum, "notification_type_enum"
)
notification_event_type_enum = create_sqlalchemy_enum(
    NotificationEventTypeEnum, "notification_event_type_enum"
)
notification_severity_enum = create_sqlalchemy_enum(
    NotificationSeverityEnum, "notification_severity_enum"
)
notification_target_type_enum = create_sqlalchemy_enum(
    NotificationTargetTypeEnum, "notification_target_type_enum"
)
notification_status_enum = create_sqlalchemy_enum(
    NotificationStatusEnum, "notification_status_enum"
)
organization_status_enum = create_sqlalchemy_enum(
    OrganizationStatusEnum, "organization_status_enum"
)
org_user_status_enum = create_sqlalchemy_enum(OrgUserStatusEnum, "org_user_status_enum")
org_user_role_enum = create_sqlalchemy_enum(OrgUserRoleEnum, "org_user_role_enum")
org_user_permission_enum = create_sqlalchemy_enum(
    OrgUserPermissionEnum, "org_user_permission_enum"
)
delete_permission_enum = create_sqlalchemy_enum(
    DeletePermissionEnum, "delete_permission_enum"
)

__all__ = [
    "admin_role_enum",
    "audit_action_enum",
    "audit_severity_enum",
    "audit_target_type_enum",
    "ehr_sync_status_enum",
    "ehr_integration_status_enum",
    "notification_type_enum",
    "notification_event_type_enum",
    "notification_severity_enum",
    "notification_target_type_enum",
    "notification_status_enum",
    "organization_status_enum",
    "org_user_status_enum",
    "org_user_role_enum",
    "org_user_permission_enum",
    "delete_permission_enum",
]
