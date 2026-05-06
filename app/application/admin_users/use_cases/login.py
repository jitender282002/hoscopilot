from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from opentelemetry import trace
from opentelemetry.trace.status import Status, StatusCode

from app.application.admin_users.dto.request.auth import LoginAdminDTO
from app.application.admin_users.dto.request.refresh_token import RefreshTokenDTO
from app.application.admin_users.dto.response.auth import AdminLoginResponseDTO
from app.core.config import Settings
from app.core.middleware.request_context import request_context_var
from app.core.security import JWTService, Argon2PasswordService
from app.core.security.hybrid_auth import HybridAuthService
from app.domain.admin_users.events import event_login, event_login_failed
from app.domain.admin_users.exceptions import (
    AdminInactiveError,
    InvalidAdminCredentialsError,
)
from app.domain.admin_users.interfaces import AdminUserRepository
from app.domain.enums.user_type import UserType
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork


class BaseAuthUseCase:
    """Base class for authentication use cases."""

    def __init__(
        self,
        repository: AdminUserRepository,
        jwt_service: JWTService,
        unit_of_work: UnitOfWork,
        settings: Settings,
        password_service: Optional[Argon2PasswordService] = None,
        hybrid_auth_service: Optional[HybridAuthService] = None,
    ) -> None:
        self._repository = repository
        self._jwt_service = jwt_service
        self._unit_of_work = unit_of_work
        self._settings = settings
        self._password_service = password_service
        self._hybrid_auth_service = hybrid_auth_service
        self._access_expires = settings.JWT_ACCESS_TOKEN_EXPIRE_SECONDS
        self._refresh_expires = settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600

    def _create_tokens(self, admin: Any) -> Dict[str, str]:
        """Helper method to create access and refresh tokens."""
        token_data = {
            "sub": str(admin.id),
            "email": str(admin.email),
            "username": str(admin.username),
            "role": admin.role.value
            if hasattr(admin.role, "value")
            else str(admin.role),
            "user_type": UserType.ADMIN.value
            if hasattr(UserType.ADMIN, "value")
            else str(UserType.ADMIN),
        }

        return {
            "access_token": self._jwt_service.create_access_token(subject=token_data),
            "refresh_token": self._jwt_service.create_refresh_token(subject=token_data),
        }


class LoginAdminUseCase(BaseAuthUseCase):
    """Authenticate administrator & issue access + refresh tokens."""

    def __init__(
        self,
        repository: AdminUserRepository,
        jwt_service: JWTService,
        unit_of_work: UnitOfWork,
        password_service: Argon2PasswordService,
        settings: Settings,
        hybrid_auth_service: HybridAuthService,
    ) -> None:
        super().__init__(
            repository=repository,
            jwt_service=jwt_service,
            unit_of_work=unit_of_work,
            settings=settings,
            password_service=password_service,
            hybrid_auth_service=hybrid_auth_service,
        )

    async def execute(
        self,
        request: LoginAdminDTO | RefreshTokenDTO,
    ) -> AdminLoginResponseDTO:
        """Authenticate user (login) or refresh tokens based on DTO type."""
        tracer = trace.get_tracer(__name__)

        # Branch by DTO type to support both login and refresh flows
        if isinstance(request, RefreshTokenDTO):
            return await self._refresh_tokens(request)

        with tracer.start_as_current_span("admin_login") as span:
            # Add span attributes here
            # span.set_attribute("key", value)
            span.set_attribute("user.identifier", request.identifier)

            request_context = request_context_var.get()
            actor_ip = (
                getattr(request_context, "ip", "unknown")
                if request_context
                else "unknown"
            )
            actor_user_agent = (
                getattr(request_context, "user_agent", "unknown")
                if request_context
                else "unknown"
            )
            span.set_attribute("request.ip", actor_ip)
            span.set_attribute("request.user_agent", actor_user_agent)

            # --- 1. Find and authenticate user ---
            async with self._unit_of_work as uow:
                admin = None
                identifier = request.identifier

                # Use optimized verify_credentials method (handles both email and username)
                admin = await self._repository.verify_credentials(
                    identifier=identifier, password=request.password
                )

                if not admin:
                    # Log failed login attempt
                    failed_event = event_login_failed(
                        email=identifier,
                        failure_reason="Invalid credentials",
                        ip_address=actor_ip,
                        user_agent=actor_user_agent,
                    )
                    uow.collect([failed_event])
                    await uow.commit_audit_events()
                    span.set_status(Status(StatusCode.ERROR, "Invalid credentials"))
                    raise InvalidAdminCredentialsError("Invalid email or password")

                # --- 2. Check if admin is active ---
                if not admin.is_active:
                    # Log failed login attempt
                    failed_event = event_login_failed(
                        email=str(admin.email),
                        failure_reason="Admin account inactive",
                        ip_address=actor_ip,
                        user_agent=actor_user_agent,
                    )
                    uow.collect([failed_event])
                    await uow.commit_audit_events()
                    span.set_status(Status(StatusCode.ERROR, "Admin account inactive"))
                    raise AdminInactiveError(admin_id=admin.id)

                # --- 3. Check if admin is superadmin ---
                if admin.role.is_superadmin():
                    # For superadmin, we might want to add additional checks
                    pass

                # --- 4. Update last login time ---
                admin = admin.patch(last_login_at=datetime.now(timezone.utc))
                await self._repository.update(admin)

                # --- 5. Log successful login ---
                login_event = event_login(
                    user=admin,
                    ip_address=actor_ip,
                    user_agent=actor_user_agent,
                )
                uow.collect([login_event])
                await uow.commit_audit_events()

                # --- 6. Generate tokens ---
                tokens = self._create_tokens(admin)

                # --- 7. Return response ---
                if admin.id is None:
                    span.set_status(Status(StatusCode.ERROR, "Admin ID is missing"))
                    raise InvalidAdminCredentialsError("Admin ID is missing")

                span.set_status(Status(StatusCode.OK))
                span.set_attribute("user.id", str(admin.id))
                span.set_attribute("user.email", str(admin.email))
                span.set_attribute("user.role", str(admin.role))

                return AdminLoginResponseDTO(
                    id=admin.id,
                    email=str(admin.email),
                    name=admin.name,
                    username=str(admin.username),
                    role=admin.role,
                    access_token=tokens["access_token"],
                    refresh_token=tokens["refresh_token"],
                    expires_in=self._access_expires,
                    last_login_at=admin.last_login_at,
                    device=(
                        request_context.device.model_dump()
                        if request_context
                        and hasattr(request_context, "device")
                        and request_context.device
                        else None
                    ),
                    fingerprint=(
                        request.fingerprint if hasattr(request, "fingerprint") else None
                    ),
                )

    async def _refresh_tokens(self, request: RefreshTokenDTO) -> AdminLoginResponseDTO:
        """Validate refresh token and issue new tokens for the admin user."""
        tracer = trace.get_tracer(__name__)

        with tracer.start_as_current_span("admin_refresh_tokens") as span:
            span.set_attribute("token.type", "refresh")

            # Decode and validate refresh token using existing JWTService API
            token_payload = await self._jwt_service.decode_token_async(
                request.refresh_token,
                verify_exp=True,
                verify_aud=True,
                check_blacklist=True,
            )

            # Ensure we are dealing with a refresh token
            if token_payload.type != "refresh":
                span.set_status(Status(StatusCode.ERROR, "Invalid token type"))
                raise InvalidAdminCredentialsError("Invalid token type for refresh")

            async with self._unit_of_work as uow:
                admin = await self._repository.get_by_id(int(token_payload.sub))
                if not admin or admin.id is None:
                    span.set_status(Status(StatusCode.ERROR, "Admin not found"))
                    raise InvalidAdminCredentialsError(
                        "Admin not found for refresh token"
                    )

                if not admin.is_active:
                    span.set_status(Status(StatusCode.ERROR, "Admin account inactive"))
                    raise AdminInactiveError(admin_id=admin.id)

                tokens = self._create_tokens(admin)

            if admin.id is None:
                span.set_status(Status(StatusCode.ERROR, "Admin ID is missing"))
                raise InvalidAdminCredentialsError("Admin ID is missing")

            span.set_status(Status(StatusCode.OK))
            span.set_attribute("user.id", str(admin.id))
            span.set_attribute("user.email", str(admin.email))

            return AdminLoginResponseDTO(
                id=admin.id,
                email=str(admin.email),
                name=admin.name,
                username=str(admin.username),
                role=admin.role,
                access_token=tokens["access_token"],
                refresh_token=tokens["refresh_token"],
                expires_in=self._access_expires,
                last_login_at=admin.last_login_at,
                device=None,
                fingerprint=None,
            )
