from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any, TYPE_CHECKING

from app.domain.enums import AdminRoleEnum
from app.domain.enums.audit import (
    AuditTargetTypeEnum,
    AuditActionEnum,
    AuditSeverityEnum,
)
from app.domain.shared.events import DomainAuditEvent
from app.domain.shared.mixins.timestamps import utcnow
from app.domain.shared.value_objects.hashed_password import HashedPassword

if TYPE_CHECKING:
    from app.domain.admin_users.entities import AdminUser


# ------------------------------------------------------------
# Base AdminUser Event (inherits DomainAuditEvent)
# ------------------------------------------------------------
@dataclass(frozen=True)
class AdminUserEvent(DomainAuditEvent):
    actor_admin_id: int
    old_data: Dict[str, Any] | None = None
    new_data: Dict[str, Any] | None = None
    occurred_at: datetime = field(default_factory=utcnow)


# ------------------------------------------------------------
# Specific domain events
# ------------------------------------------------------------


@dataclass(frozen=True)
class AdminUserCreated(AdminUserEvent):
    """Raised when a new AdminUser is created."""


@dataclass(frozen=True)
class AdminUserUpdated(AdminUserEvent):
    """Raised when an admin user's profile is updated."""

    pass


@dataclass(frozen=True)
class AdminUserPasswordChanged(AdminUserEvent):
    new_password: str | None = None


@dataclass(frozen=True)
class AdminUserLogin(AdminUserEvent):
    """Raised when an admin user successfully logs in."""

    ip_address: str | None = None
    user_agent: str | None = None


@dataclass(frozen=True)
class AdminUserLoginFailed(AdminUserEvent):
    """Raised when an admin user login attempt fails."""

    failure_reason: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None


@dataclass(frozen=True)
class AdminUserRoleChanged(AdminUserEvent):
    new_role: AdminRoleEnum | None = None


@dataclass(frozen=True)
class AdminUserActivated(AdminUserEvent):
    pass


@dataclass(frozen=True)
class AdminUserDeactivated(AdminUserEvent):
    pass


@dataclass(frozen=True)
class AdminUserSoftDeleted(AdminUserEvent):
    pass


@dataclass(frozen=True)
class AdminUserRestored(AdminUserEvent):
    pass


@dataclass(frozen=True)
class AdminUserPermanentDeleted(AdminUserEvent):
    pass


@dataclass(frozen=True)
class AdminUserPasswordResetRequested(AdminUserEvent):
    ip_address: str | None = None
    user_agent: str | None = None


@dataclass(frozen=True)
class AdminUserPasswordResetCompleted(AdminUserEvent):
    ip_address: str | None = None
    user_agent: str | None = None


@dataclass(frozen=True)
class AdminUserPasswordResetFailed(AdminUserEvent):
    failure_reason: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None


@dataclass(frozen=True)
class AdminUserSessionRevoked(AdminUserEvent):
    revoke_all: bool = True
    revoked_sessions_count: int | None = None


def event_user_created(user: AdminUser, actor_id: int) -> AdminUserCreated:
    return AdminUserCreated(
        actor_admin_id=actor_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ADMIN_USER.value,
        action=AuditActionEnum.ADMIN_CREATED.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data=user.to_dict(),
    )


def event_password_changed(
    user: AdminUser, new_pass: HashedPassword, actor_id: int
) -> AdminUserPasswordChanged:
    return AdminUserPasswordChanged(
        actor_admin_id=actor_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ADMIN_USER.value,
        action=AuditActionEnum.ADMIN_PASSWORD_RESET_TRIGGERED.value,
        severity=AuditSeverityEnum.WARNING.value,
        old_data={"password": "***"},
        new_data={"password": "***"},
        new_password=new_pass.value,
    )


def event_login(
    user: AdminUser, ip_address: str | None = None, user_agent: str | None = None
) -> AdminUserLogin:
    return AdminUserLogin(
        actor_admin_id=user.id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ADMIN_USER.value,
        action=AuditActionEnum.ADMIN_LOGIN_SUCCESS.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={"last_login_at": str(utcnow())},
        ip_address=ip_address,
        user_agent=user_agent,
    )


def event_login_failed(
    email: str,
    failure_reason: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AdminUserLoginFailed:
    return AdminUserLoginFailed(
        target_id=email,
        target_type=AuditTargetTypeEnum.ADMIN_USER.value,
        action=AuditActionEnum.ADMIN_LOGIN_FAILED.value,
        severity=AuditSeverityEnum.WARNING.value,
        new_data={"failure_reason": failure_reason},
        failure_reason=failure_reason,
        ip_address=ip_address,
        user_agent=user_agent,
    )


def event_role_changed(
    user: AdminUser, old_role: AdminRoleEnum, new_role: AdminRoleEnum, actor_id: int
) -> AdminUserRoleChanged:
    return AdminUserRoleChanged(
        actor_admin_id=actor_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ADMIN_USER.value,
        action=AuditActionEnum.ROLE_CHANGE.value,
        severity=AuditSeverityEnum.WARNING.value,
        old_data={"role": old_role.value},
        new_data={"role": new_role.value},
        new_role=new_role,
    )


def event_activated(user: AdminUser, actor_id: int) -> AdminUserActivated:
    return AdminUserActivated(
        actor_admin_id=actor_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ADMIN_USER.value,
        action=AuditActionEnum.STATUS_CHANGE.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={"is_active": True},
    )


def event_deactivated(user: AdminUser, actor_id: int) -> AdminUserDeactivated:
    return AdminUserDeactivated(
        actor_admin_id=actor_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ADMIN_USER.value,
        action=AuditActionEnum.STATUS_CHANGE.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={"is_active": False},
    )


def event_soft_deleted(user: AdminUser, actor_id: int) -> AdminUserSoftDeleted:
    return AdminUserSoftDeleted(
        actor_admin_id=actor_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ADMIN_USER.value,
        action=AuditActionEnum.DELETE.value,
        severity=AuditSeverityEnum.CRITICAL.value,
        new_data={"deleted_at": str(user.deleted_at)},
    )


def event_restored(user: AdminUser, actor_id: int) -> AdminUserRestored:
    return AdminUserRestored(
        actor_admin_id=actor_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ADMIN_USER.value,
        action=AuditActionEnum.CREATE.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={"deleted_at": None, "is_active": True},
    )


def event_permanent_deleted(
    user: AdminUser, actor_id: int | None = None
) -> AdminUserPermanentDeleted:
    return AdminUserPermanentDeleted(
        actor_admin_id=actor_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ADMIN_USER.value,
        action=AuditActionEnum.DELETE.value,
        severity=AuditSeverityEnum.CRITICAL.value,
        new_data={"permanently_deleted_at": str(utcnow())},
    )


def event_password_reset_requested(
    user: AdminUser,
    actor_id: int,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AdminUserPasswordResetRequested:
    return AdminUserPasswordResetRequested(
        actor_admin_id=actor_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ADMIN_USER.value,
        action=AuditActionEnum.ADMIN_PASSWORD_RESET_TRIGGERED.value,
        severity=AuditSeverityEnum.INFO.value,
        ip_address=ip_address,
        user_agent=user_agent,
    )


def event_password_reset_completed(
    user: AdminUser,
    actor_id: int,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AdminUserPasswordResetCompleted:
    return AdminUserPasswordResetCompleted(
        actor_admin_id=actor_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ADMIN_USER.value,
        action=AuditActionEnum.PASSWORD_RESET_COMPLETED.value,
        severity=AuditSeverityEnum.INFO.value,
        new_data={"password_reset_at": str(utcnow())},
        ip_address=ip_address,
        user_agent=user_agent,
    )


def event_password_reset_failed(
    user: AdminUser,
    actor_id: int,
    failure_reason: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AdminUserPasswordResetFailed:
    return AdminUserPasswordResetFailed(
        actor_admin_id=actor_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ADMIN_USER.value,
        action=AuditActionEnum.PASSWORD_RESET_FAILED.value,
        severity=AuditSeverityEnum.WARNING.value,
        failure_reason=failure_reason,
        ip_address=ip_address,
        user_agent=user_agent,
    )


def event_session_revoked(
    user: AdminUser,
    actor_id: int,
    revoke_all: bool = True,
    revoked_sessions_count: int | None = None,
) -> AdminUserSessionRevoked:
    return AdminUserSessionRevoked(
        actor_admin_id=actor_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ADMIN_USER.value,
        action=AuditActionEnum.SESSION_REVOKED.value,
        severity=AuditSeverityEnum.INFO.value,
        revoke_all=revoke_all,
        revoked_sessions_count=revoked_sessions_count,
    )


def event_user_updated(
    user: AdminUser, actor_id: int, old_data: Dict[str, Any], new_data: Dict[str, Any]
) -> AdminUserUpdated:
    return AdminUserUpdated(
        actor_admin_id=actor_id,
        target_id=str(user.id),
        target_type=AuditTargetTypeEnum.ADMIN_USER.value,
        action=AuditActionEnum.UPDATE.value,
        severity=AuditSeverityEnum.INFO.value,
        old_data=old_data,
        new_data=new_data,
    )
