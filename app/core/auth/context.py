"""Authentication context utilities for resolving current user."""

from __future__ import annotations

from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from fastapi import Request
    from app.domain.admin_users.entities import AdminUser
    from app.domain.org_users.entities import OrgUser


class AuthContext:
    """Helper class to extract authentication context from requests."""

    @staticmethod
    def get_current_admin_id(request: Request) -> Optional[int]:
        """
        Get the current authenticated admin user ID from request context.

        Args:
            request: FastAPI request object

        Returns:
            Admin user ID if authenticated, None otherwise
        """
        # This should be populated by authentication middleware
        return getattr(request.state, "current_admin_id", None)

    @staticmethod
    def get_current_org_user_id(request: Request) -> Optional[int]:
        """
        Get the current authenticated org user ID from request context.

        Args:
            request: FastAPI request object

        Returns:
            Org user ID if authenticated, None otherwise
        """
        # This should be populated by authentication middleware
        return getattr(request.state, "current_org_user_id", None)

    @staticmethod
    def get_current_admin_user(request: Request) -> Optional[AdminUser]:
        """
        Get the current authenticated admin user entity from request context.

        Args:
            request: FastAPI request object

        Returns:
            Admin user entity if authenticated, None otherwise
        """
        return getattr(request.state, "current_admin_user", None)

    @staticmethod
    def get_current_org_user(request: Request) -> Optional[OrgUser]:
        """
        Get the current authenticated org user entity from request context.

        Args:
            request: FastAPI request object

        Returns:
            Org user entity if authenticated, None otherwise
        """
        return getattr(request.state, "current_org_user", None)

    @staticmethod
    def get_actor_id_for_admin_operations(request: Request) -> int:
        """
        Get the actor ID for admin operations from request context.

        Args:
            request: FastAPI request object

        Returns:
            Admin user ID

        Raises:
            ValueError: If no authenticated admin user found
        """
        admin_id = AuthContext.get_current_admin_id(request)
        if admin_id is None:
            raise ValueError("No authenticated admin user found in request context")
        return admin_id

    @staticmethod
    def get_actor_id_for_org_operations(request: Request) -> int:
        """
        Get the actor ID for org operations from request context.

        Args:
            request: FastAPI request object

        Returns:
            Org user ID

        Raises:
            ValueError: If no authenticated org user found
        """
        org_user_id = AuthContext.get_current_org_user_id(request)
        if org_user_id is None:
            raise ValueError("No authenticated org user found in request context")
        return org_user_id


def require_authenticated_admin(request: Request) -> int:
    """
    Dependency function to require authenticated admin user.

    Args:
        request: FastAPI request object

    Returns:
        Admin user ID

    Raises:
        ValueError: If no authenticated admin user found
    """
    return AuthContext.get_actor_id_for_admin_operations(request)


def require_authenticated_org_user(request: Request) -> int:
    """
    Dependency function to require authenticated org user.

    Args:
        request: FastAPI request object

    Returns:
        Org user ID

    Raises:
        ValueError: If no authenticated org user found
    """
    return AuthContext.get_actor_id_for_org_operations(request)
