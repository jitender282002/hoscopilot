"""DEPRECATED: Use app.core.auth instead.

This module re-exports auth dependencies for backward compatibility only.
All new code should import from app.core.auth.
"""

# Re-export from canonical location
from app.core.auth import (
    CurrentUser,
    get_current_user,
    get_current_user_for_audit,
    require_authenticated,
    require_admin,
    require_superadmin,
    require_org_member,
    require_org_admin,
    get_current_admin_entity,
    get_current_superadmin_entity,
)

__all__ = [
    "CurrentUser",
    "get_current_user",
    "get_current_user_for_audit",
    "require_authenticated",
    "require_admin",
    "require_superadmin",
    "require_org_member",
    "require_org_admin",
    "get_current_admin_entity",
    "get_current_superadmin_entity",
]
