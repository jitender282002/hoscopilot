from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

import opentelemetry.trace as trace

from app.core.security.password import Argon2PasswordService
from app.domain.admin_users.entities import AdminUser
from app.domain.admin_users.exceptions import (
    AdminPermissionDeniedError,
    AdminPasswordPolicyError,
)
from app.domain.admin_users.interfaces import AdminUserRepository
from app.domain.enums import AdminRoleEnum
from app.domain.shared.value_objects.email import Email
from app.domain.shared.value_objects.username import Username

tracer = trace.get_tracer(__name__)


class UserCreationService:
    """Shared service for admin user creation logic."""

    def __init__(
        self,
        repository: AdminUserRepository,
        password_service: Argon2PasswordService,
    ):
        self._repository = repository
        self._password_service = password_service

    async def validate_and_create_user(
        self,
        dto: Any,  # Should be CreateAdminDTO or similar
        created_by: Optional[AdminUser] = None,
        skip_permission_check: bool = False,
    ) -> Tuple[Optional[AdminUser], Optional[Dict[str, Any]]]:
        """
        Validate and create a single admin user.

        Args:
            dto: User creation DTO
            created_by: Admin user creating this account
            skip_permission_check: If True, skip permission validation (for bulk operations)

        Returns:
            Tuple of (created_user, error_dict)
        """
        with tracer.start_as_current_span("user_creation.validate_and_create") as span:
            try:
                # Permission check
                if not skip_permission_check:
                    self._check_permissions(created_by)

                # Validate input
                if not all([dto.email, dto.username, dto.password]):
                    return None, {
                        "error": "Email, username, and password are required",
                        "email": dto.email,
                        "username": dto.username,
                    }

                # Check for existing users
                existing_error = await self._check_existing(dto.email, dto.username)
                if existing_error:
                    return None, existing_error

                # Validate password
                self._validate_password(dto.password)

                # Create user
                admin = AdminUser(
                    email=Email(str(dto.email)),
                    username=Username(dto.username),
                    password=self._password_service.hash(dto.password),
                    role=getattr(dto, "role", AdminRoleEnum.ADMIN),
                    name=getattr(dto, "name", dto.username),
                    created_by=created_by.id if created_by else None,
                )

                return admin, None

            except Exception as e:
                span.record_exception(e)
                return None, {
                    "error": str(e),
                    "email": dto.email,
                    "username": dto.username,
                }

    @staticmethod
    def _check_permissions(created_by: Optional[AdminUser]):
        """Verify that the user has permission to create an admin account."""
        if not created_by:
            raise AdminPermissionDeniedError(
                "Authentication required to create admin accounts"
            )

        if created_by.role != AdminRoleEnum.SUPERADMIN:
            raise AdminPermissionDeniedError(
                f"Only superadmins can create admin accounts. Current role: {created_by.role}"
            )

    async def _check_existing(
        self, email: str, username: str
    ) -> Optional[Dict[str, Any]]:
        """Check if a user with the given email or username already exists."""
        existing_email = await self._repository.get_by_email(email=email)
        existing_username = await self._repository.get_by_username(username=username)

        if existing_email or existing_username:
            return {
                "error": "Email or Username already exists",
                "email": email,
                "username": username,
            }
        return None

    @staticmethod
    def _validate_password(password: str):
        """Validate password meets complexity requirements."""
        if (
            len(password) < 12
            or not any(c.isupper() for c in password)
            or not any(c.islower() for c in password)
            or not any(c.isdigit() for c in password)
            or not any(not c.isalnum() for c in password)
        ):
            raise AdminPasswordPolicyError(
                "Password must be at least 12 characters long and include "
                "uppercase, lowercase, number, and special character"
            )
