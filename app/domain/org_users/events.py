from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any, TYPE_CHECKING, List

from app.domain.enums import OrgUserRoleEnum, OrgUserPermissionEnum, OrgUserStatusEnum
from app.domain.enums.audit import (
    AuditTargetTypeEnum,
    AuditActionEnum,
    AuditSeverityEnum,
)
from app.domain.shared.events import DomainAuditEvent
from app.domain.shared.mixins.timestamps import utcnow
from app.domain.shared.value_objects.hashed_password import HashedPassword

if TYPE_CHECKING:
    from app.domain.org_users.entities import OrgUser


# ------------------------------------------------------------
# Base OrgUser Event (inherits DomainAuditEvent)
# ------------------------------------------------------------
@dataclass(frozen=True)
class OrgUserEvent(DomainAuditEvent):
    actor_admin_id: int | None = None
    organization_id: int
    old_data: Dict[str, Any] | None = None
    new_data: Dict[str, Any] | None = None
    occurred_at: datetime = field(default_factory=utcnow)


# ------------------------------------------------------------
# Specific domain events
# ------------------------------------------------------------


@dataclass(frozen=True)
class OrgUserCreated(OrgUserEvent):
    """Raised when a new OrgUser is created."""


@dataclass(frozen=True)
class OrgUserPasswordChanged(OrgUserEvent):
    new_password: str | None = None


@dataclass(frozen=True)
class OrgUserLogin(OrgUserEvent):
    """Raised when an org user successfully logs in."""

    ip_address: str | None = None
    user_agent: str | None = None


@dataclass(frozen=True)
class OrgUserLoginFailed(OrgUserEvent):
    """Raised when an org user login attempt fails."""

    failure_reason: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None


@dataclass(frozen=True)
class OrgUserRoleChanged(OrgUserEvent):
    new_role: OrgUserRoleEnum | None = None


@dataclass(frozen=True)
class OrgUserPermissionsChanged(OrgUserEvent):
    new_permissions: List[OrgUserPermissionEnum] | None = None


@dataclass(frozen=True)
class OrgUserStatusChanged(OrgUserEvent):
    new_status: OrgUserStatusEnum | None = None


@dataclass(frozen=True)
class OrgUserActivated(OrgUserEvent):
    pass


@dataclass(frozen=True)
class OrgUserDeactivated(OrgUserEvent):
    pass


@dataclass(frozen=True)
class OrgUserSoftDeleted(OrgUserEvent):
    pass


@dataclass(frozen=True)
class OrgUserRestored(OrgUserEvent):
    pass


@dataclass(frozen=True)
class OrgUserInvitationCreated(OrgUserEvent):
    invite_email: str | None = None
    invite_token: str | None = None
    expires_at: str | None = None


@dataclass(frozen=True)
class OrgUserInvitationResent(OrgUserEvent):
    invite_email: str | None = None
    invite_token: str | None = None
    expires_at: str | None = None


@dataclass(frozen=True)
class OrgUserInvitationAccepted(OrgUserEvent):
    invite_email: str | None = None
    invite_token: str | None = None


@dataclass(frozen=True)
class OrgUserPasswordResetRequested(OrgUserEvent):
    ip_address: str | None = None
    user_agent: str | None = None


@dataclass(frozen=True)
class OrgUserPasswordResetCompleted(OrgUserEvent):
    ip_address: str | None = None
    user_agent: str | None = None


@dataclass(frozen=True)
class OrgUserPasswordResetFailed(OrgUserEvent):
    failure_reason: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None


def event_user_created(user: OrgUser, actor_id: int | None = None) -> OrgUserCreated:
    return OrgUserCreated(
        actor_admin_id=actor_id,
        organization_id=user.organization_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ORG_USER.value,
        action=AuditActionEnum.CREATE.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data=user.to_dict(),
    )


def event_password_changed(
    user: OrgUser, new_pass: HashedPassword, actor_id: int | None = None
) -> OrgUserPasswordChanged:
    return OrgUserPasswordChanged(
        actor_admin_id=actor_id,
        organization_id=user.organization_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ORG_USER.value,
        action=AuditActionEnum.PASSWORD_RESET_COMPLETED.value,
        severity=AuditSeverityEnum.WARNING.value,
        old_data={"password": "***"},
        new_data={"password": "***"},
        new_password=new_pass.value,
    )


def event_login(
    user: OrgUser, ip_address: str | None = None, user_agent: str | None = None
) -> OrgUserLogin:
    return OrgUserLogin(
        actor_org_user_id=user.id,
        organization_id=user.organization_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ORG_USER.value,
        action=AuditActionEnum.AUTH_FAILURE.value,  # Using AUTH_FAILURE as generic login event
        severity=AuditSeverityEnum.INFO.value,
        new_data={"last_login_at": str(utcnow())},
        ip_address=ip_address,
        user_agent=user_agent,
    )


def event_login_failed(
    email: str,
    failure_reason: str,
    organization_id: int | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> OrgUserLoginFailed:
    return OrgUserLoginFailed(
        organization_id=organization_id,
        target_id=email,
        target_type=AuditTargetTypeEnum.ORG_USER.value,
        action=AuditActionEnum.AUTH_FAILURE.value,
        severity=AuditSeverityEnum.WARNING.value,
        new_data={"failure_reason": failure_reason},
        failure_reason=failure_reason,
        ip_address=ip_address,
        user_agent=user_agent,
    )


def event_role_changed(
    user: OrgUser,
    old_role: OrgUserRoleEnum,
    new_role: OrgUserRoleEnum,
    actor_id: int | None = None,
) -> OrgUserRoleChanged:
    return OrgUserRoleChanged(
        actor_admin_id=actor_id,
        organization_id=user.organization_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ORG_USER.value,
        action=AuditActionEnum.ROLE_CHANGE.value,
        severity=AuditSeverityEnum.WARNING.value,
        old_data={"role": old_role.value},
        new_data={"role": new_role.value},
        new_role=new_role,
    )


def event_permissions_changed(
    user: OrgUser,
    old_permissions: List[OrgUserPermissionEnum],
    new_permissions: List[OrgUserPermissionEnum],
    actor_id: int | None = None,
) -> OrgUserPermissionsChanged:
    return OrgUserPermissionsChanged(
        actor_admin_id=actor_id,
        organization_id=user.organization_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ORG_USER.value,
        action=AuditActionEnum.UPDATE.value,
        severity=AuditSeverityEnum.WARNING.value,
        old_data={"permissions": [p.value for p in old_permissions]},
        new_data={"permissions": [p.value for p in new_permissions]},
        new_permissions=new_permissions,
    )


def event_status_changed(
    user: OrgUser,
    old_status: OrgUserStatusEnum,
    new_status: OrgUserStatusEnum,
    actor_id: int | None = None,
) -> OrgUserStatusChanged:
    return OrgUserStatusChanged(
        actor_admin_id=actor_id,
        organization_id=user.organization_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ORG_USER.value,
        action=AuditActionEnum.USER_STATUS_CHANGE.value,
        severity=AuditSeverityEnum.INFO.value,
        old_data={"status": old_status.value},
        new_data={"status": new_status.value},
        new_status=new_status,
    )


def event_activated(user: OrgUser, actor_id: int | None = None) -> OrgUserActivated:
    return OrgUserActivated(
        actor_admin_id=actor_id,
        organization_id=user.organization_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ORG_USER.value,
        action=AuditActionEnum.USER_STATUS_CHANGE.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={"is_active": True, "status": "ACTIVE"},
    )


def event_deactivated(user: OrgUser, actor_id: int | None = None) -> OrgUserDeactivated:
    return OrgUserDeactivated(
        actor_admin_id=actor_id,
        organization_id=user.organization_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ORG_USER.value,
        action=AuditActionEnum.USER_STATUS_CHANGE.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={"is_active": False, "status": "DEACTIVATED"},
    )


def event_soft_deleted(
    user: OrgUser, actor_id: int | None = None
) -> OrgUserSoftDeleted:
    return OrgUserSoftDeleted(
        actor_admin_id=actor_id,
        organization_id=user.organization_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ORG_USER.value,
        action=AuditActionEnum.DELETE.value,
        severity=AuditSeverityEnum.CRITICAL.value,
        new_data={"deleted_at": str(user.deleted_at), "status": "DELETED"},
    )


def event_restored(user: OrgUser, actor_id: int | None = None) -> OrgUserRestored:
    return OrgUserRestored(
        actor_admin_id=actor_id,
        organization_id=user.organization_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ORG_USER.value,
        action=AuditActionEnum.CREATE.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={"deleted_at": None, "is_active": True, "status": "ACTIVE"},
    )


def event_invitation_created(
    organization_id: int,
    invite_email: str,
    invite_token: str,
    expires_at: str,
    actor_id: int | None = None,
) -> OrgUserInvitationCreated:
    return OrgUserInvitationCreated(
        actor_admin_id=actor_id,
        organization_id=organization_id,
        target_id=invite_token,  # Use token as target_id for invitations
        target_type=AuditTargetTypeEnum.ORG_USER.value,
        action=AuditActionEnum.INVITE_CREATED.value,
        severity=AuditSeverityEnum.INFO.value,
        invite_email=invite_email,
        invite_token=invite_token,
        expires_at=expires_at,
    )


def event_invitation_resent(
    organization_id: int,
    invite_email: str,
    invite_token: str,
    expires_at: str,
    actor_id: int | None = None,
) -> OrgUserInvitationResent:
    return OrgUserInvitationResent(
        actor_admin_id=actor_id,
        organization_id=organization_id,
        target_id=invite_token,  # Use token as target_id for invitations
        target_type=AuditTargetTypeEnum.ORG_USER.value,
        action=AuditActionEnum.INVITE_RESENT.value,
        severity=AuditSeverityEnum.INFO.value,
        invite_email=invite_email,
        invite_token=invite_token,
        expires_at=expires_at,
    )


def event_invitation_accepted(
    organization_id: int,
    invite_email: str,
    invite_token: str,
    user_id: int,
    actor_id: int | None = None,
) -> OrgUserInvitationAccepted:
    return OrgUserInvitationAccepted(
        actor_admin_id=actor_id,
        organization_id=organization_id,
        target_id=str(user_id),  # Use user_id as target_id for accepted invitations
        target_type=AuditTargetTypeEnum.ORG_USER.value,
        action=AuditActionEnum.INVITE_ACCEPTED.value,
        severity=AuditSeverityEnum.INFO.value,
        invite_email=invite_email,
        invite_token=invite_token,
    )


def event_password_reset_requested(
    user: OrgUser,
    actor_id: int | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> OrgUserPasswordResetRequested:
    return OrgUserPasswordResetRequested(
        actor_org_user_id=actor_id,
        organization_id=user.organization_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ORG_USER.value,
        action=AuditActionEnum.PASSWORD_RESET_REQUESTED.value,
        severity=AuditSeverityEnum.INFO.value,
        ip_address=ip_address,
        user_agent=user_agent,
    )


def event_password_reset_completed(
    user: OrgUser,
    actor_id: int | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> OrgUserPasswordResetCompleted:
    return OrgUserPasswordResetCompleted(
        actor_org_user_id=actor_id,
        organization_id=user.organization_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ORG_USER.value,
        action=AuditActionEnum.PASSWORD_RESET_COMPLETED.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={"password_reset_at": str(utcnow())},
        ip_address=ip_address,
        user_agent=user_agent,
    )


def event_password_reset_failed(
    user: OrgUser | None,
    actor_id: int | None = None,
    failure_reason: str = "unknown",
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> OrgUserPasswordResetFailed:
    return OrgUserPasswordResetFailed(
        actor_org_user_id=actor_id,
        organization_id=user.organization_id if user else None,
        target_id=str(user.id) if user else "unknown",
        target_type=AuditTargetTypeEnum.ORG_USER.value,
        action=AuditActionEnum.PASSWORD_RESET_FAILED.value,
        severity=AuditSeverityEnum.WARNING.value,
        failure_reason=failure_reason,
        ip_address=ip_address,
        user_agent=user_agent,
    )
