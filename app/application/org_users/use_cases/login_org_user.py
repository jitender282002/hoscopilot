from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any
from typing import Optional

import opentelemetry.trace as trace

from app.application.org_users.dto.request.auth import LoginOrgUserDTO
from app.core.config import Settings
from app.core.middleware.request_context import request_context_var
from app.core.security import JWTService, Argon2PasswordService
from app.core.security.hybrid_auth import HybridAuthService
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.org_users.events import event_login, event_login_failed
from app.domain.org_users.exceptions import (
    OrgUserNotFoundError,
    OrgUserInactiveError,
    InvalidOrgUserCredentialsError,
)
from app.domain.org_users.repository.interfaces import OrgUserRepository
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class LoginOrgUserUseCase:
    """
    Use case for authenticating org users and generating JWT tokens.
    """

    def __init__(
        self,
        repository: OrgUserRepository,
        jwt_service: JWTService,
        password_service: Argon2PasswordService,
        unit_of_work: UnitOfWork,
        settings: Settings,
        hybrid_auth_service: HybridAuthService,
        audit_logger: Any,
        logger: Any = None,
    ):
        self._repository = repository
        self._jwt_service = jwt_service
        self._password_service = password_service
        self._unit_of_work = unit_of_work
        self._settings = settings
        self._hybrid_auth_service = hybrid_auth_service
        self._audit_logger = audit_logger
        self._logger = logger
        self._access_expires = settings.JWT_ACCESS_TOKEN_EXPIRE_SECONDS
        self._refresh_expires = settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600

    async def execute(
        self,
        login_dto: LoginOrgUserDTO,
        organization_id: Optional[int] = None,
    ) -> dict:
        """
        Authenticate an org user and return JWT tokens.

        Args:
            login_dto: Login credentials
            organization_id: Organization ID (optional, will be resolved if None)
            response: FastAPI Response object for cookie setting

        Returns:
            Dict containing access token, refresh token, and user info

        Raises:
            OrgUserNotFoundError: If user not found
            OrgUserInactiveError: If user is inactive
            InvalidOrgUserCredentialsError: If credentials are invalid
        """
        with tracer.start_as_current_span("org_users.login") as span:
            identifier = login_dto.identifier
            span.set_attribute("identifier", identifier)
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
            span.set_attribute("ip_address", actor_ip)
            span.set_attribute("user_agent", actor_user_agent)

            user = None
            identifier = login_dto.identifier

            # --- 0. Resolve Organization ID if missing ---
            # If organization_id is in DTO, it takes precedence
            if login_dto.organization_id is not None:
                organization_id = login_dto.organization_id

            if organization_id:
                span.set_attribute("organization_id", organization_id)

            async with self._unit_of_work as uow:
                if organization_id is None:
                    # Dynamic resolution: find first active user across organizations
                    user = await self._repository.find_active_user_by_identifier(
                        identifier
                    )
                    if not user:
                        # Log failed login attempt (unknown org)
                        failed_event = event_login_failed(
                            email=identifier,
                            failure_reason="User not found (dynamic org resolution)",
                            organization_id=0,  # Unknown org
                            ip_address=actor_ip,
                            user_agent=actor_user_agent,
                        )
                        uow.collect([failed_event])
                        await uow.commit_audit_events()

                        # Central Audit Log - Failure
                        await self._audit_logger.log_event(
                            event_type="login_failed",
                            user_id="unknown",
                            details={
                                "action": AuditActionEnum.LOGIN_FAILED,
                                "target_type": AuditTargetTypeEnum.ORG_USER,
                                "identifier": identifier,
                                "reason": "User not found (dynamic org resolution)",
                                "ip_address": actor_ip,
                            },
                        )

                        span.set_status(
                            trace.Status(trace.StatusCode.ERROR, "User not found")
                        )
                        if self._logger:
                            self._logger.warning(
                                f"Login failed: User not found (dynamic) - {identifier}"
                            )

                        raise OrgUserNotFoundError(
                            user_id=None, email=None, organization_id=0
                        )
                    # Found user, set organization_id for subsequent logic
                    organization_id = user.organization_id
                    span.set_attribute("resolved_organization_id", organization_id)
                else:
                    # Standard lookup with known organization_id
                    # --- 1. Find user by identifier (email or username) ---

                    # First try to find by email if it looks like an email
                    if (
                        "@" in login_dto.identifier
                        and "." in login_dto.identifier.split("@")[-1]
                    ):
                        user = await self._repository.get_by_email(
                            email=login_dto.identifier, organization_id=organization_id
                        )

                    # If not found by email or not an email format, try by username
                    if not user:
                        user = await self._repository.get_by_username(
                            username=login_dto.identifier,
                            organization_id=organization_id,
                        )

                if not user:
                    # Log failed login attempt
                    failed_event = event_login_failed(
                        email=identifier,
                        failure_reason="User not found",
                        organization_id=organization_id,
                        ip_address=actor_ip,
                        user_agent=actor_user_agent,
                    )
                    uow.collect([failed_event])
                    await uow.commit_audit_events()

                    # Central Audit Log - Failure
                    await self._audit_logger.log_event(
                        event_type="login_failed",
                        user_id="unknown",
                        details={
                            "action": AuditActionEnum.LOGIN_FAILED,
                            "target_type": AuditTargetTypeEnum.ORG_USER,
                            "identifier": identifier,
                            "organization_id": organization_id,
                            "reason": "User not found",
                            "ip_address": actor_ip,
                        },
                    )

                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, "User not found")
                    )
                    if self._logger:
                        self._logger.warning(
                            f"Login failed: User not found - {identifier} in org {organization_id}"
                        )

                    # Check if identifier is email or username and raise appropriate exception
                    if "@" in identifier and "." in identifier.split("@")[-1]:
                        raise OrgUserNotFoundError(
                            email=identifier, organization_id=organization_id
                        )
                    else:
                        raise OrgUserNotFoundError(
                            user_id=None, email=None, organization_id=organization_id
                        )

                # --- 2. Check if user is active ---
                if not user.is_active:
                    # Log failed login attempt
                    failed_event = event_login_failed(
                        email=identifier if "@" in identifier else None,
                        failure_reason="User inactive",
                        organization_id=user.organization_id,
                        ip_address=actor_ip,
                        user_agent=actor_user_agent,
                    )
                    uow.collect([failed_event])
                    await uow.commit_audit_events()

                    # Central Audit Log - Failure
                    await self._audit_logger.log_event(
                        event_type="login_failed",
                        user_id=str(user.id),
                        details={
                            "action": AuditActionEnum.LOGIN_FAILED,
                            "target_type": AuditTargetTypeEnum.ORG_USER,
                            "identifier": identifier,
                            "organization_id": user.organization_id,
                            "reason": "User inactive",
                            "ip_address": actor_ip,
                        },
                    )

                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, "User inactive")
                    )
                    if self._logger:
                        self._logger.warning(
                            f"Login failed: User inactive - {identifier}"
                        )

                    raise OrgUserInactiveError(
                        f"User account is inactive"
                    )

                # --- 3. Verify password ---
                if not self._password_service.verify(
                    login_dto.password, user.password.value
                ):
                    # Log failed login attempt
                    failed_event = event_login_failed(
                        email=identifier if "@" in identifier else None,
                        failure_reason="Invalid password",
                        organization_id=user.organization_id,
                        ip_address=actor_ip,
                        user_agent=actor_user_agent,
                    )
                    uow.collect([failed_event])
                    await uow.commit_audit_events()

                    # Central Audit Log - Failure
                    await self._audit_logger.log_event(
                        event_type="login_failed",
                        user_id=str(user.id),
                        details={
                            "action": AuditActionEnum.LOGIN_FAILED,
                            "target_type": AuditTargetTypeEnum.ORG_USER,
                            "identifier": identifier,
                            "organization_id": user.organization_id,
                            "reason": "Invalid password",
                            "ip_address": actor_ip,
                        },
                    )

                    span.set_status(
                        trace.Status(trace.StatusCode.ERROR, "Invalid password")
                    )
                    if self._logger:
                        self._logger.warning(
                            f"Login failed: Invalid password for user {user.id} (identifier: {identifier})"
                        )

                    # Raise error with clear message for wrong password
                    raise InvalidOrgUserCredentialsError(
                        "Invalid email/username or password. Please check your credentials and try again."
                    )

                # --- 4. Check password expiration (30 days) ---
                password_expired = False
                if user.password_changed_at:
                    days_since_password_change = (datetime.now(timezone.utc) - user.password_changed_at).days
                    if days_since_password_change >= 30:
                        password_expired = True
                elif user.created_at:
                    # If password_changed_at is None, use created_at as fallback
                    days_since_creation = (datetime.now(timezone.utc) - user.created_at).days
                    if days_since_creation >= 30:
                        password_expired = True

                # --- 5. Update login time and log successful login ---
                login_time = datetime.now(timezone.utc)
                user_with_login_time = user.patch(last_login_at=login_time)

                updated_user = await self._repository.update(
                    entity=user_with_login_time,
                )

                # --- 5. Log successful login event ---
                login_event = event_login(
                    user=user,
                    ip_address=actor_ip,
                    user_agent=actor_user_agent,
                )
                uow.collect([login_event])

                # Central Audit Log - Success
                await self._audit_logger.log_event(
                    event_type="login_success",
                    user_id=str(user.id),
                    details={
                        "action": AuditActionEnum.LOGIN,
                        "target_type": AuditTargetTypeEnum.ORG_USER,
                        "identifier": identifier,
                        "organization_id": user.organization_id,
                        "ip_address": actor_ip,
                    },
                )

                await uow.commit_audit_events()

                span.set_status(trace.Status(trace.StatusCode.OK))
                if self._logger:
                    self._logger.info(
                        f"Login successful: {user.email.value}",
                        extra={
                            "user_id": user.id,
                            "organization_id": user.organization_id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )

        # --- 6. Token generation ---
        issued_at = login_time  # Use the same timestamp we used for last_login_at
        jti = str(uuid.uuid4().hex)

        access_token = self._jwt_service.create_access_token(
            subject={
                "sub": str(user.id),
                "email": user.email.value,
                "user_type": "org_user",
                "organization_id": user.organization_id,
                "role": user.role.value if user.role else None,
                "permissions": [p.value for p in user.permissions]
                if user.permissions
                else [],
            },
            expires_in=self._access_expires,
        )

        refresh_token = self._jwt_service.create_refresh_token(
            subject={
                "sub": str(user.id),
                "email": user.email.value,
                "user_type": "org_user",
                "organization_id": user.organization_id,
                "role": user.role.value if user.role else None,
                "permissions": [p.value for p in user.permissions]
                if user.permissions
                else [],
            },
        )

        # --- 7. Notes on Hybrid Auth ---
        # Cookie setting has been moved to the controller layer to decouple
        # the use case from the HTTP response object.
        # The controller should use the returned tokens to set cookies if needed.

        # --- 8. Return response ---
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": self._access_expires,
            "password_expired": password_expired,
            "password_expired_message": "Your password has expired. Please reset your password." if password_expired else None,
            "user": {
                "id": user.id,
                "email": user.email.value,
                "username": user.username.value,
                "name": user.name,
                "role": user.role.value if user.role else None,
                "permissions": [p.value for p in user.permissions]
                if user.permissions
                else [],
                "organization_id": user.organization_id,
                "is_active": user.is_active,
                "created_at": user.created_at.isoformat() if user.created_at else None,
                "updated_at": user.updated_at.isoformat() if user.updated_at else None,
            },
        }
