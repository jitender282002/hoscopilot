from __future__ import annotations

from typing import Optional

from app.domain.organizations.entities import Organization
from app.infrastructure.db.models.organization import OrganizationModel


class OrganizationMapper:
    """Mapper for Organization entity and model conversions."""

    @staticmethod
    def to_domain(model: Optional[OrganizationModel]) -> Optional[Organization]:
        """Convert OrganizationModel to Organization domain entity."""
        if not model:
            return None

        # Calculate user count: active org_users + pending invitations
        user_count = 0
        # Count active org_users (excluding soft-deleted users)
        if hasattr(model, "org_users") and model.org_users is not None:
            user_count += sum(
                1 for user in model.org_users if not user.deleted_at and user.is_active
            )
        # Count pending invitations
        if hasattr(model, "invitations") and model.invitations is not None:
            user_count += sum(
                1 for invitation in model.invitations 
                if invitation.status == "pending"
            )

        return Organization(
            id=model.id,
            name=model.name,
            external_ref=model.external_ref,
            status=model.status,
            # is_active is computed property on entity, no need to map
            is_deleted=model.deleted_at is not None,
            deleted_at=model.deleted_at,
            deleted_by_admin_id=getattr(model, "deleted_by_admin_id", None),
            restored_at=getattr(model, "restored_at", None),
            created_by=model.created_by,
            created_at=model.created_at,
            updated_at=model.updated_at,
            updated_by=None,  # Not tracked in DB model currently
            user_count=user_count,
        )

    @staticmethod
    def to_model(entity: Organization) -> OrganizationModel:
        """Convert Organization domain entity to OrganizationModel (for new records)."""
        return OrganizationModel(
            name=entity.name,
            external_ref=entity.external_ref,
            status=entity.status,
            # is_active removed from model
            created_by=entity.created_by,
        )

    @staticmethod
    def update_model(
        model: OrganizationModel, entity: Organization
    ) -> OrganizationModel:
        """Update existing OrganizationModel from Organization domain entity."""
        model.name = entity.name
        model.external_ref = entity.external_ref
        model.status = entity.status
        # is_active removed from model
        model.deleted_at = entity.deleted_at

        # Update soft-delete fields if they exist on the model
        if hasattr(model, "deleted_by_admin_id"):
            model.deleted_by_admin_id = entity.deleted_by_admin_id
        if hasattr(model, "restored_at"):
            model.restored_at = entity.restored_at

        return model
