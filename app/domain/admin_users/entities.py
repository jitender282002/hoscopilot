from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import List

from app.domain.admin_users.events import (
    event_user_created,
    event_password_changed,
    event_role_changed,
    event_activated,
    event_deactivated,
    event_soft_deleted,
    event_restored,
    event_permanent_deleted,
    AdminUserCreated,
    AdminUserPasswordChanged,
    AdminUserActivated,
    AdminUserPermanentDeleted,
)
from app.domain.admin_users.exceptions import AdminPermissionDeniedError
from app.domain.enums import AdminRoleEnum
from app.domain.shared.mixins.timestamps import utcnow, TimestampMixin
from app.domain.shared.value_objects.email import Email
from app.domain.shared.value_objects.hashed_password import HashedPassword
from app.domain.shared.value_objects.username import Username


@dataclass(frozen=True, slots=True)
class AdminUser(TimestampMixin):
    email: Email
    username: Username
    password: HashedPassword
    role: AdminRoleEnum

    id: int | None = None
    name: str | None = None
    is_active: bool = True
    is_deleted: bool = False
    last_login_at: datetime | None = None

    # Soft delete
    deleted_at: datetime | None = None
    deleted_by_admin_id: int | None = None
    restored_at: datetime | None = None
    restored_by_admin_id: int | None = None

    # Audit
    created_by: int | None = None
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)
    updated_by: int | None = None

    _events: List = field(default_factory=list, compare=False)

    # ==========================
    # 🔥 PATCH = State Mutation
    # ==========================

    def patch(self, **fields) -> "AdminUser":
        """Partial immutable update like PATCH semantics"""
        return replace(self, updated_at=utcnow(), **fields)

    def collect_event(self, event) -> None:
        self._events.append(event)

    def pull_events(self) -> list:
        events = self._events.copy()
        self._events.clear()
        return events

    # ==========================
    # 🚀 Domain Mutations
    # ==========================
    @classmethod
    def create(
        cls,
        user_id: int,
        username: Username,
        email: Email,
        password: HashedPassword,
        role: AdminRoleEnum,
        actor_id: int | None = None,
    ) -> tuple["AdminUser", AdminUserCreated]:
        user = cls(
            id=user_id, email=email, password=password, role=role, username=username
        )
        event = event_user_created(user, actor_id)
        user._events.append(event)
        return user, event

    def change_password(
        self, new_password: HashedPassword, actor_id: int | None = None
    ) -> tuple["AdminUser", AdminUserPasswordChanged]:
        user = self.patch(password=new_password)
        event = event_password_changed(user, new_password, actor_id)
        user.collect_event(event)
        return user, event

    def change_role(self, new_role: AdminRoleEnum, actor_id: int | None = None):
        # Prevent self-role upgrade
        if actor_id == self.id:
            if (
                self.role == AdminRoleEnum.ADMIN
                and new_role == AdminRoleEnum.SUPERADMIN
            ):
                raise AdminPermissionDeniedError(
                    action="change role",
                    reason="Admins cannot upgrade their own role to superadmin",
                )
            if (
                self.role == AdminRoleEnum.SUPERADMIN
                and new_role == AdminRoleEnum.ADMIN
            ):
                raise AdminPermissionDeniedError(
                    action="change role",
                    reason="Superadmins cannot demote their own role",
                )

        old_role = self.role
        user = self.patch(role=new_role)
        event = event_role_changed(user, old_role, new_role, actor_id)
        user.collect_event(event)
        return user, event

    def activate(
        self, actor_id: int | None = None
    ) -> tuple["AdminUser", AdminUserActivated]:
        user = self.patch(is_active=True)
        event = event_activated(user, actor_id)
        user.collect_event(event)
        return user, event

    def deactivate(self, actor_id: int | None = None):
        user = self.patch(is_active=False)
        event = event_deactivated(user, actor_id)
        user.collect_event(event)
        return user, event

    def soft_delete(self, actor_id: int | None = None):
        user = self.patch(
            is_deleted=True,
            deleted_at=utcnow(),
            deleted_by_admin_id=actor_id,
        )
        event = event_soft_deleted(user, actor_id)
        user.collect_event(event)
        return user, event

    def restore(self, actor_id: int | None = None):
        user = self.patch(
            is_deleted=False,
            is_active=True,
            deleted_at=None,
            deleted_by_admin_id=None,
            restored_at=utcnow(),
            restored_by_admin_id=actor_id,
        )
        event = event_restored(user, actor_id)
        user.collect_event(event)
        return user, event

    def permanent_delete(
        self, actor_id: int | None = None
    ) -> tuple["AdminUser", "AdminUserPermanentDeleted"]:
        """Permanently delete the admin user - this is irreversible"""
        user = self.patch(is_deleted=True, is_active=False, deleted_at=utcnow())
        event = event_permanent_deleted(user, actor_id)
        user.collect_event(event)
        return user, event

    # ==========================
    # Serialization Output
    # ==========================
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "email": self.email,
            "role": self.role.value,
            "is_active": self.is_active,
            "is_deleted": self.is_deleted,
            "deleted_at": str(self.deleted_at) if self.deleted_at else None,
            "created_at": str(self.created_at),
            "updated_at": str(self.updated_at),
        }
