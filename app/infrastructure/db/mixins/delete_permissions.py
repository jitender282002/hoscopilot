from __future__ import annotations

from app.domain.enums import DeletePermissionEnum


class DeletePermissionMixin:
    """
    Mixin providing the delete_permission field for models.

    This ensures every model consistently declares:
        delete_permission: DeletePermissionEnum

    Actual permission logic is implemented in:
        application/infrastructure/db/permissions/soft_delete_user.py
    """

    # Override in each model if model-specific delete permissions are needed.
    delete_permission: DeletePermissionEnum = DeletePermissionEnum.SUPERADMIN_ONLY

    def get_delete_permission(self) -> DeletePermissionEnum:
        """
        Returns the delete permission enum associated with this model.
        Useful for services and repository layers.
        """
        return self.delete_permission
