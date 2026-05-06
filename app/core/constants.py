"""URL path constants for the application.

This module contains all URL path constants to avoid hardcoded values
throughout the codebase.
"""

__all__ = [
    "ADMIN_PASSWORD_RESET_PATH",
    "ORG_USER_PASSWORD_RESET_PATH",
    "ORG_USER_INVITATION_VERIFY_PATH",
    "ORG_USER_INVITATION_ACCEPT_PATH",
    "TOKEN_QUERY_PARAM",
    "ORG_ID_QUERY_PARAM",
]

# Admin Password Reset Paths
ADMIN_PASSWORD_RESET_PATH = "/acuron/reset-password"

# Organization User Paths
ORG_USER_PASSWORD_RESET_PATH = "/org-users/reset-password"
ORG_USER_INVITATION_VERIFY_PATH = "/invite/verify"
ORG_USER_INVITATION_ACCEPT_PATH = "/invite/accept"

# Query Parameter Names
TOKEN_QUERY_PARAM = "token"
ORG_ID_QUERY_PARAM = "org_id"
