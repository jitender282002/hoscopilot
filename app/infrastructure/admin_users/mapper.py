from __future__ import annotations

from app.domain.admin_users.entities import AdminUser
from app.domain.shared.value_objects.email import Email
from app.domain.shared.value_objects.hashed_password import HashedPassword
from app.domain.shared.value_objects.username import Username
from app.infrastructure.db.models.admin_user import AdminUserModel


from app.domain.enums import AdminRoleEnum


class AdminUserMapper:
    # ---------------------- Model -> Domain -----------------------
    @staticmethod
    def to_domain(model: AdminUserModel) -> AdminUser:
        # Avoid triggering SQLAlchemy lazy-loading (which causes MissingGreenlet).
        # Prefer the FK if present, or use already-loaded value from __dict__.

        return AdminUser(
            id=model.id,
            name=model.name,
            email=Email(model.email),
            username=Username(model.username),
            password=HashedPassword(model.password),  # Wrap string in HashedPassword
            is_active=model.is_active,
            role=AdminRoleEnum(model.role),
            created_by=model.created_by,
            last_login_at=model.last_login_at,
            created_at=model.created_at,
            updated_at=model.updated_at,
            deleted_at=model.deleted_at,
            is_deleted=model.deleted_at is not None,
            deleted_by_admin_id=model.deleted_by_admin_id,
            restored_at=model.restored_at,
            restored_by_admin_id=model.restored_by_admin_id,
        )

    # ---------------------- Domain -> Model (new instance) --------
    @staticmethod
    def to_model(entity: AdminUser) -> AdminUserModel:
        return AdminUserModel(
            id=entity.id,
            name=entity.name,
            email=entity.email.value,
            username=entity.username.value,
            password=entity.password.value,  # Extract string value from HashedPassword
            is_active=entity.is_active,
            role=entity.role.value,
            created_by=entity.created_by,
            last_login_at=entity.last_login_at,
        )

    # ---------------------- Domain -> Model (update db row) -------
    @staticmethod
    def update_model(model: AdminUserModel, entity: AdminUser) -> AdminUserModel:
        model.name = entity.name
        model.email = entity.email.value
        model.username = entity.username.value
        model.password = (
            entity.password.value
        )  # Extract string value from HashedPassword
        model.is_active = entity.is_active
        model.role = entity.role.value
        model.created_by_id = entity.created_by
        model.last_login_at = entity.last_login_at
        model.updated_at = entity.updated_at

        model.deleted_at = entity.deleted_at
        model.deleted_by_admin_id = entity.deleted_by_admin_id
        model.restored_at = entity.restored_at
        model.restored_by_admin_id = entity.restored_by_admin_id
        return model
