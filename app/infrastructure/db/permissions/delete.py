from __future__ import annotations

from app.domain.enums import DeletePermissionEnum, OrgUserRoleEnum, AdminRoleEnum


class DeletionPermissionChecker:
    # ---------------------------------------------------------
    # CENTRAL PERMISSION TABLE (eliminates 95% redundancy)
    # ---------------------------------------------------------
    ADMIN_RULES: dict[DeletePermissionEnum, set[AdminRoleEnum]] = {
        DeletePermissionEnum.SUPERADMIN_ONLY: {AdminRoleEnum.SUPERADMIN},
        DeletePermissionEnum.ADMIN_ONLY: {
            AdminRoleEnum.ADMIN,
            AdminRoleEnum.SUPERADMIN,
        },
        # For org_admin_or_superadmin → on admin_users side only superadmin qualifies
        DeletePermissionEnum.ORG_ADMIN_OR_SUPERADMIN: {AdminRoleEnum.SUPERADMIN},
    }

    ORG_USER_RULES: dict[DeletePermissionEnum, set[OrgUserRoleEnum]] = {
        DeletePermissionEnum.ORG_ADMIN_ONLY: {OrgUserRoleEnum.ADMIN},
        DeletePermissionEnum.ORG_USER_ONLY: {
            OrgUserRoleEnum.ADMIN,
            OrgUserRoleEnum.USER,
        },
        # org_admin_or_superadmin → org side only org admin_users qualifies
        DeletePermissionEnum.ORG_ADMIN_OR_SUPERADMIN: {OrgUserRoleEnum.ADMIN},
    }

    @staticmethod
    def can_delete(
        permission: DeletePermissionEnum, *, admin=None, org_user=None
    ) -> bool:
        # --------------------------------------
        # Global rules first
        # --------------------------------------
        if permission == DeletePermissionEnum.NO_ONE:
            return False

        if permission == DeletePermissionEnum.EVERYONE:
            return True

        # --------------------------------------
        # Admin rule matching (clean & O(1))
        # --------------------------------------
        if admin:
            admin_roles = DeletionPermissionChecker.ADMIN_RULES.get(permission)
            if admin_roles and admin.role in admin_roles:
                return True

        # --------------------------------------
        # Org user rule matching (clean & O(1))
        # --------------------------------------
        if org_user:
            org_roles = DeletionPermissionChecker.ORG_USER_RULES.get(permission)
            if org_roles and org_user.role in org_roles:
                return True

        return False
