"""Authentication and Authorization Package.

This package provides a unified, clean interface for handling authentication
and authorization throughout the application. It follows Clean Architecture
and SOLID principles.

Usage:
    from app.core.auth import (
        # Models
        CurrentUser,

        # Core dependencies
        get_current_user,
        get_current_user_for_audit,

        # Role-based
        require_role,
        require_admin,
        require_superadmin,
        require_org_admin,
        require_org_member,

        # Permission-based
        require_permission,
        require_any_permission,
        require_all_permissions,

        # Combined
        require_auth,
        require_authenticated,

        # Special
        RequireAdminOrganizationManagement,

        # Context utilities
        AuthContext,
    )

Architecture:
    - models.py: Auth-related value objects (CurrentUser)
    - dependencies.py: FastAPI dependencies for auth/authz
    - context.py: Request context utilities
"""

# Context utilities
from .context import (
    AuthContext,
    require_authenticated_admin,
    require_authenticated_org_user,
)

# Context-based dependencies (from middleware)
from .context_dependencies import (
    get_current_user_from_request,
    require_authenticated_user,
    get_optional_current_user,
)

# Special authorization
from .dependencies import RequireAdminOrganizationManagement

# Entity resolution
from .dependencies import (
    get_current_admin_entity,
    get_current_superadmin_entity,
)

# Core authentication dependencies
from .dependencies import (
    get_current_user,
    get_current_user_for_audit,
)

# Combined authentication + authorization
from .dependencies import (
    require_auth,
    require_authenticated,
    require_superadmin_or_admin,
    require_org_admin_or_user,
)

# Permission-based access control
from .dependencies import (
    require_permission,
    require_any_permission,
    require_all_permissions,
    require_admin_read,
    require_admin_write,
    require_org_read,
    require_org_write,
)

# Role-based access control
from .dependencies import (
    require_role,
    require_superadmin,
    require_admin,
    require_admin_only,
    require_admin_auto,
    require_org_admin,
    require_org_user,
    require_org_member,
)

# Models
from .models import CurrentUser

__all__ = [
    # Models
    "CurrentUser",
    # Core
    "get_current_user",
    "get_current_user_for_audit",
    # Role-based
    "require_role",
    "require_superadmin",
    "require_admin",
    "require_admin_only",
    "require_admin_auto",
    "require_org_admin",
    "require_org_user",
    "require_org_member",
    # Permission-based
    "require_permission",
    "require_any_permission",
    "require_all_permissions",
    "require_admin_read",
    "require_admin_write",
    "require_org_read",
    "require_org_write",
    # Combined
    "require_auth",
    "require_authenticated",
    "require_superadmin_or_admin",
    "require_org_admin_or_user",
    # Entity Resolution
    "get_current_admin_entity",
    "get_current_superadmin_entity",
    # Special
    "RequireAdminOrganizationManagement",
    # Context
    "AuthContext",
    "require_authenticated_admin",
    "require_authenticated_org_user",
    # Context-based (from middleware)
    "get_current_user_from_request",
    "require_authenticated_user",
    "get_optional_current_user",
]
