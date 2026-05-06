from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import List, TYPE_CHECKING

from app.domain.enums.organization import (
    OrgUserRoleEnum,
    OrgUserPermissionEnum,
    OrgUserStatusEnum,
)
from app.domain.shared.mixins.timestamps import utcnow, TimestampMixin
from app.domain.shared.value_objects.email import Email
from app.domain.shared.value_objects.hashed_password import HashedPassword
from app.domain.shared.value_objects.username import Username

# Import event classes to avoid circular imports
if TYPE_CHECKING:
    pass

from app.domain.org_users.exceptions import OrgUserPermissionDeniedError


@dataclass(frozen=True, slots=True)
class OrgUser(TimestampMixin):
    # ... (intermediate lines) ...

    email: Email
    username: Username
    password: HashedPassword
    role: OrgUserRoleEnum
    organization_id: int

    id: int | None = None
    name: str | None = None
    is_active: bool = True
    is_deleted: bool = False
    permissions: List[OrgUserPermissionEnum] = field(default_factory=list)
    status: OrgUserStatusEnum = OrgUserStatusEnum.INVITED
    last_login_at: datetime | None = None
    password_changed_at: datetime | None = None
    profile_photo_url: str | None = None

    # Soft delete
    deleted_at: datetime | None = None
    deleted_by_admin_id: int | None = None
    deleted_by_org_user_id: int | None = None
    restored_at: datetime | None = None
    restored_by_admin_id: int | None = None
    restored_by_org_user_id: int | None = None

    # Audit
    created_by: int | None = None
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)

    _events: List = field(default_factory=list, compare=False)

    # ==========================
    # 🔥 PATCH = State Mutation
    # ==========================

    def patch(self, **fields) -> "OrgUser":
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
        username: Username,
        email: Email,
        password: HashedPassword,
        role: OrgUserRoleEnum,
        organization_id: int,
        user_id: int | None = None,
        name: str | None = None,
        permissions: List[OrgUserPermissionEnum] | None = None,
        actor_id: int | None = None,
    ) -> tuple["OrgUser", "OrgUserCreated"]:
        user = cls(
            id=user_id,
            email=email,
            password=password,
            role=role,
            username=username,
            organization_id=organization_id,
            name=name,
            permissions=permissions or [],
        )
        from app.domain.org_users.events import event_user_created

        event = event_user_created(user, actor_id)
        user._events.append(event)
        return user, event

    def change_password(
        self, new_password: HashedPassword, actor_id: int | None = None
    ) -> tuple["OrgUser", "OrgUserPasswordChanged"]:
        user = self.patch(password=new_password)
        from app.domain.org_users.events import event_password_changed

        event = event_password_changed(user, new_password, actor_id)
        user.collect_event(event)
        return user, event

    def change_role(self, new_role: OrgUserRoleEnum, actor_id: int | None = None):
        # Prevent self-role upgrade
        if actor_id == self.id:
            if self.role == OrgUserRoleEnum.USER and new_role == OrgUserRoleEnum.ADMIN:
                raise OrgUserPermissionDeniedError(
                    action="change role",
                    reason="Users cannot upgrade their own role to admin",
                )
            if self.role == OrgUserRoleEnum.ADMIN and new_role == OrgUserRoleEnum.USER:
                raise OrgUserPermissionDeniedError(
                    action="change role",
                    reason="Admins cannot demote their own role",
                )

        old_role = self.role
        user = self.patch(role=new_role)
        from app.domain.org_users.events import event_role_changed

        event = event_role_changed(user, old_role, new_role, actor_id)
        user.collect_event(event)
        return user, event

    def change_permissions(
        self, new_permissions: List[OrgUserPermissionEnum], actor_id: int | None = None
    ):
        old_permissions = self.permissions
        user = self.patch(permissions=new_permissions)
        from app.domain.org_users.events import event_permissions_changed

        event = event_permissions_changed(
            user, old_permissions, new_permissions, actor_id
        )
        user.collect_event(event)
        return user, event

    def change_status(self, new_status: OrgUserStatusEnum, actor_id: int | None = None):
        old_status = self.status
        user = self.patch(status=new_status)
        from app.domain.org_users.events import event_status_changed

        event = event_status_changed(user, old_status, new_status, actor_id)
        user.collect_event(event)
        return user, event

    def activate(
        self, actor_id: int | None = None
    ) -> tuple["OrgUser", "OrgUserActivated"]:
        user = self.patch(is_active=True, status=OrgUserStatusEnum.ACTIVE)
        from app.domain.org_users.events import event_activated

        event = event_activated(user, actor_id)
        user.collect_event(event)
        return user, event

    def deactivate(self, actor_id: int | None = None):
        user = self.patch(is_active=False, status=OrgUserStatusEnum.INACTIVE)
        from app.domain.org_users.events import event_deactivated

        event = event_deactivated(user, actor_id)
        user.collect_event(event)
        return user, event

    def soft_delete(self, actor_id: int | None = None, actor_is_admin: bool = True):
        """Soft delete the user.

        Args:
            actor_id: ID of the user performing the deletion
            actor_is_admin: True if actor is an admin, False if org user
        """
        if actor_is_admin:
            user = self.patch(
                is_deleted=True,
                is_active=False,
                deleted_at=utcnow(),
                status=OrgUserStatusEnum.INACTIVE,
                deleted_by_admin_id=actor_id,
            )
        else:
            user = self.patch(
                is_deleted=True,
                is_active=False,
                deleted_at=utcnow(),
                status=OrgUserStatusEnum.INACTIVE,
                deleted_by_org_user_id=actor_id,
            )
        from app.domain.org_users.events import event_soft_deleted

        event = event_soft_deleted(user, actor_id)
        user.collect_event(event)
        return user, event

    def restore(self, actor_id: int | None = None, actor_is_admin: bool = True):
        if actor_is_admin:
            user = self.patch(
                is_deleted=False,
                is_active=True,
                deleted_at=None,
                deleted_by_admin_id=None,
                deleted_by_org_user_id=None,
                restored_at=utcnow(),
                restored_by_admin_id=actor_id,
                status=OrgUserStatusEnum.ACTIVE,
            )
        else:
            user = self.patch(
                is_deleted=False,
                is_active=True,
                deleted_at=None,
                deleted_by_admin_id=None,
                deleted_by_org_user_id=None,
                restored_at=utcnow(),
                restored_by_org_user_id=actor_id,
                status=OrgUserStatusEnum.ACTIVE,
            )
        from app.domain.org_users.events import event_restored

        event = event_restored(user, actor_id)
        user.collect_event(event)
        return user, event

    def has_permission(self, permission: OrgUserPermissionEnum) -> bool:
        """Check if the user has a specific permission.

        Args:
            permission: The permission to check

        Returns:
            bool: True if user has the permission
        """
        # Admins have all permissions implicitly (if that's the business rule)
        # For now, we'll check explicit permissions list + role-based logic if needed.
        # Assuming permissions list is the source of truth for granular permissions.

        # If user is Org Admin, they might have all permissions?
        # For now, let's stick to explicit checking.

        return permission in self.permissions

    def __post_init__(self):
        """Validate state consistency after initialization."""
        # Validate status vs is_active consistency
        if self.is_active:
            if self.status not in (OrgUserStatusEnum.ACTIVE, OrgUserStatusEnum.INVITED):
                raise ValueError(
                    f"Invalid state: is_active=True but status is {self.status.value}. "
                    "Active users must have status ACTIVE or INVITED."
                )
        else:
            # If inactive, status should not be ACTIVE (unless explicitly allowed by some edge case,
            # but generally inactive means not ACTIVE)
            if self.status == OrgUserStatusEnum.ACTIVE:
                raise ValueError(
                    "Invalid state: is_active=False but status is ACTIVE. "
                    "Inactive users cannot have status ACTIVE."
                )

        # Validate deleted state consistency
        if self.is_deleted:
            if self.deleted_at is None:
                raise ValueError(
                    "Invalid state: is_deleted=True but deleted_at is None"
                )
            if (
                self.status != OrgUserStatusEnum.INACTIVE
                and self.status.value != "DELETED"
            ):
                # Note: "DELETED" might not be in the enum, assuming INACTIVE is used for soft delete based on usage
                # If "DELETED" is not in enum, we check against INACTIVE.
                # Checking previous code: status=OrgUserStatusEnum.INACTIVE is set on soft_delete.
                if self.status != OrgUserStatusEnum.INACTIVE:
                    raise ValueError(
                        f"Invalid state: is_deleted=True but status is {self.status.value}. "
                        "Deleted users must be INACTIVE."
                    )

    # ==========================
    # Serialization Output
    # ==========================
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "email": self.email.value if self.email else None,
            "username": self.username.value if self.username else None,
            "role": self.role.value,
            "organization_id": self.organization_id,
            "permissions": [p.value for p in self.permissions],
            "status": self.status.value,
            "is_active": self.is_active,
            "is_deleted": self.is_deleted,
            "deleted_at": str(self.deleted_at) if self.deleted_at else None,
            "created_at": str(self.created_at),
            "updated_at": str(self.updated_at),
        }


@dataclass(frozen=True, slots=True)
class Organization(TimestampMixin):
    """Organization entity for org_users domain."""

    name: str
    id: int | None = None
    is_active: bool = True
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "is_active": self.is_active,
            "created_at": str(self.created_at),
            "updated_at": str(self.updated_at),
        }


@dataclass(frozen=True, slots=True)
class Invitation(TimestampMixin):
    """Invitation entity for org_users domain."""

    email: Email
    organization_id: int
    invited_by_id: int
    role: OrgUserRoleEnum

    id: int | None = None
    token: str | None = None
    permissions: list[str] = field(default_factory=list)
    status: str = "pending"
    expires_at: datetime | None = None
    accepted_at: datetime | None = None
    is_accepted: bool = False
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "email": self.email.value if self.email else None,
            "organization_id": self.organization_id,
            "invited_by_id": self.invited_by_id,
            "role": self.role.value,
            "permissions": self.permissions,
            "status": self.status,
            "token": self.token,
            "expires_at": str(self.expires_at) if self.expires_at else None,
            "accepted_at": str(self.accepted_at) if self.accepted_at else None,
            "is_accepted": self.is_accepted,
            "created_at": str(self.created_at),
            "updated_at": str(self.updated_at),
        }
