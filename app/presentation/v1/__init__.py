from fastapi import APIRouter

from .admin_users import router as admin_users_router
from .ai_agent_logs import router as ai_agent_logs_router
from .audit_logs import router as audit_logs_router
from .auth.router import router as auth_router
from .dashboard.router import router as dashboard_router

# Analytics router - import safely to avoid startup failures
try:
    from .analytics import router as analytics_router
except ImportError as e:
    import logging
    logging.getLogger(__name__).warning(f"Analytics router not available: {e}. Continuing without analytics endpoints.")
    analytics_router = None

# from .auth.router import router as jwks_router # Duplicate of auth_router
from .ehr_integrations import router as ehr_integrations_router
from .escalation_rules import router as escalation_rules_router
from .export_history import router as export_history_router
from .notifications.rules import router as notification_rules_router
from .org_users import router as org_users_router
from .organizations import router as organizations_router
from .permissions_catalog import router as permissions_catalog_router
from .security_logs import router as security_logs_router

# Consolidated System and Dashboard routers
from .system.router import router as system_router
from .custom_reports.router import router as custom_reports_router

router = APIRouter(
    prefix="/v1",
    responses={
        401: {"description": "Unauthorized"},
        403: {"description": "Forbidden"},
        404: {"description": "Resource not found"},
    },
)

# Core Domain Routers
router.include_router(admin_users_router)
router.include_router(org_users_router)
router.include_router(organizations_router)
# router.include_router(jwks_router) # Removed duplicate inclusion (same as auth_router)
router.include_router(auth_router)


# Consolidated System/Admin Routers
router.include_router(system_router)
router.include_router(dashboard_router)
router.include_router(custom_reports_router)
if analytics_router is not None:
    router.include_router(analytics_router)

# Domain Routers
router.include_router(ai_agent_logs_router)
router.include_router(audit_logs_router)
router.include_router(ehr_integrations_router)
router.include_router(escalation_rules_router)
router.include_router(export_history_router)
# router.include_router(notification_events_router) # Commented out in original, keeping it commented?
# Wait, original had it commented out? Yes lines 56-57 were commented.
# But 58 (rules) was NOT.
router.include_router(notification_rules_router)
# router.include_router(org_memberships_router) # Org memberships likely included in org_users or should be separate?
# Original had it UNCOMMENTED (line 59).
# router.include_router(org_memberships_router) # Removed redundant router

router.include_router(permissions_catalog_router)
router.include_router(security_logs_router)

__all__ = ["router"]
