from __future__ import annotations

from app.domain.org_users.entities import OrgUser
from app.domain.shared.value_objects.email import Email
from app.domain.shared.value_objects.hashed_password import HashedPassword
from app.domain.shared.value_objects.username import Username
from app.infrastructure.db.models.org_users.user import OrgUserModel


class OrgUserMapper:
    # ---------------------- Model -> Domain -----------------------
    @staticmethod
    def to_domain(model: OrgUserModel) -> OrgUser:
        # Avoid triggering SQLAlchemy lazy-loading (which causes MissingGreenlet).
        # Prefer the FK if present, or use already-loaded value from __dict__.

        return OrgUser(
            id=model.id,
            name=model.name,
            email=Email(model.email),
            username=Username(model.username),
            password=HashedPassword(model.password),  # Wrap string in HashedPassword
            is_active=model.is_active,
            role=model.role,
            permissions=model.permissions or [],
            status=model.status,
            organization_id=model.organization_id,
            created_by=model.created_by,
            last_login_at=model.last_login_at,
            password_changed_at=getattr(model, "password_changed_at", None),
            profile_photo_url=model.profile_photo_url,
            created_at=model.created_at,
            updated_at=model.updated_at,
            deleted_at=model.deleted_at,
            is_deleted=model.deleted_at is not None,
            deleted_by_admin_id=model.deleted_by_admin_id,
            deleted_by_org_user_id=getattr(model, "deleted_by_org_user_id", None),
            restored_at=getattr(model, "restored_at", None),
            restored_by_admin_id=getattr(model, "restored_by_admin_id", None),
            restored_by_org_user_id=getattr(model, "restored_by_org_user_id", None),
        )

    # ---------------------- Domain -> Model (new instance) --------
    @staticmethod
    def to_model(entity: OrgUser) -> OrgUserModel:
        return OrgUserModel(
            id=entity.id,
            name=entity.name,
            email=entity.email.value,
            username=entity.username.value,
            password=entity.password.value,  # Extract string value from HashedPassword
            is_active=entity.is_active,
            role=entity.role,
            permissions=entity.permissions,
            status=entity.status,
            organization_id=entity.organization_id,
            created_by=entity.created_by,
            last_login_at=entity.last_login_at,
            password_changed_at=entity.password_changed_at,
            profile_photo_url=entity.profile_photo_url,
        )

    # ---------------------- Domain -> Model (update db row) -------
    @staticmethod
    def update_model(model: OrgUserModel, entity: OrgUser) -> OrgUserModel:
        model.name = entity.name
        model.email = entity.email.value
        model.username = entity.username.value
        model.password = (
            entity.password.value
        )  # Extract string value from HashedPassword
        model.is_active = entity.is_active
        model.role = entity.role
        model.permissions = entity.permissions
        model.status = entity.status
        model.organization_id = entity.organization_id
        model.created_by = entity.created_by
        model.last_login_at = entity.last_login_at
        model.password_changed_at = entity.password_changed_at
        model.profile_photo_url = entity.profile_photo_url
        model.updated_at = entity.updated_at

        model.deleted_at = entity.deleted_at
        model.deleted_by_admin_id = entity.deleted_by_admin_id
        if hasattr(model, "deleted_by_org_user_id"):
            model.deleted_by_org_user_id = entity.deleted_by_org_user_id
        if hasattr(model, "restored_at"):
            model.restored_at = entity.restored_at
        if hasattr(model, "restored_by_admin_id"):
            model.restored_by_admin_id = entity.restored_by_admin_id
        if hasattr(model, "restored_by_org_user_id"):
            model.restored_by_org_user_id = entity.restored_by_org_user_id
        return model
