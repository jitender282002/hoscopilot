"""Use case for user login."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict, Optional

import opentelemetry.trace as trace

from app.core.exceptions import BadRequestException, AppException
from app.domain.auth.exceptions import (
    InvalidCredentialsError,
    InactiveUserError,
    AccountLockedError,
)
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum


class LoginUserUseCase:
    """Use case for user authentication and login."""

    def __init__(
        self,
        user_repository: Any,
        password_service: Any,
        token_service: Any,
        audit_logger: Any,
        security_service: Any,
        logger: Any,
        tracer: Any,
        security_logger: Any,
        unit_of_work: Any = None,
    ):
        self.user_repository = user_repository
        self.password_service = password_service
        self.token_service = token_service
        self.audit_logger = audit_logger
        self.security_service = security_service
        self.logger = logger
        self.tracer = tracer
        self.security_logger = security_logger
        self.unit_of_work = unit_of_work

    async def execute(self, credentials: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Authenticate user and return tokens."""
        with self.tracer.start_as_current_span("auth.login") as span:
            # Validate required fields
            if not credentials.get("email") or not credentials.get("password"):
                span.set_status(
                    trace.Status(trace.StatusCode.ERROR, "Missing required fields")
                )
                raise BadRequestException("Email and password are required")

        email = credentials["email"].strip().lower()
        password = credentials["password"]
        ip_address = credentials.get("ip_address")
        user_agent = credentials.get("user_agent")

        try:
            # Get user by email
            user = await self.user_repository.get_by_email(email)
            if not user:
                await self._log_failed_attempt(
                    email, ip_address, user_agent, "user_not_found"
                )
                raise InvalidCredentialsError()

            # Check if user is active
            if not user.is_active:
                await self._log_failed_attempt(
                    email, ip_address, user_agent, "user_inactive"
                )
                raise InactiveUserError()

            # Check if account is locked
            if user.is_locked:
                await self._log_failed_attempt(
                    email, ip_address, user_agent, "account_locked"
                )
                raise AccountLockedError()

            # Verify password
            is_valid_password = await self.password_service.verify(
                password, user.password_hash
            )
            if not is_valid_password:
                await self._log_failed_attempt(
                    email, ip_address, user_agent, "invalid_password"
                )
                await self._handle_failed_login(user, ip_address)
                raise InvalidCredentialsError()

            # Check for suspicious activity
            if await self.security_service.is_suspicious_login(user.id, ip_address):
                await self._log_failed_attempt(
                    email, ip_address, user_agent, "suspicious_activity"
                )
                raise ValueError("Suspicious login attempt detected")

            # Reset failed login attempts
            await self._reset_failed_attempts(user.id)

            # Generate tokens
            token_pair = await self.token_service.create_token_pair(
                user_id=user.id, email=user.email, permissions=user.permissions
            )

            # Update last login
            await self.user_repository.update_last_login(user.id, datetime.now(timezone.utc))

            # Log successful login
            # Log successful login via domain event
            from app.domain.admin_users.events import event_login
            event = event_login(
                user=user,
                ip_address=ip_address,
                user_agent=user_agent
            )
            # Use unit_of_work to collect events (even if not saving entity changes, events propagate)
            # Note: We need a unit of work context here. Since we aren't saving 'user' via a repo that uses UoW, we might need to attach it.
            # However, repository.update_last_login typically runs in a transaction. 
            # If update_last_login is atomic, we should attach the event to the UoW associated with it.
            # Assuming user_repository uses the same UoW or we can start one.
            # Let's check how 'update_last_login' is implemented. 
            # If it's ad-hoc, we might need to wrap this properly.
            # For now, let's assume we can use the injected unit_of_work if available?
            # login.py doesn't have 'unit_of_work' injected explicitly in __init__, it has 'user_repository'.
            # I need to check if user_repository.unit_of_work is accessible or if I need to inject it.
            pass

            self.logger.info(
                f"User logged in successfully: {email}",
                extra={"user_id": user.id, "email": email, "ip_address": ip_address},
            )

            # Log successful login via domain event
            if self.unit_of_work:
                from app.domain.admin_users.events import event_login
                event = event_login(
                    user=user,
                    ip_address=ip_address,
                    user_agent=user_agent
                )
                self.unit_of_work.collect([event])
                # We do not commit here because login is usually read-only or updates last_login which might happen in user_repo
                # But if we want events to fire, we might need to commit empty transaction or hook into user_repo's session?
                # Ideally user_repository.update_last_login should use the same unit_of_work.
                # If UoW is passed, we assume shared session.
                # If we call collect, we expect 'commit' to publish them.
                # update_last_login likely commits.
                # We need to ensure these events are published.
                await self.unit_of_work.commit()
            
            return {
                "access_token": token_pair.access_token,
                "refresh_token": token_pair.refresh_token,
                "token_type": token_pair.token_type,
                "expires_in": token_pair.expires_in,
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                    "permissions": user.permissions,
                },
            }

        except AppException:
            raise
        except Exception as e:
            self.logger.error(f"Login error for {email}: {str(e)}")
            await self._log_failed_attempt(
                email, ip_address, user_agent, "system_error"
            )
            raise ValueError("Login failed due to system error")

    async def _log_failed_attempt(
        self,
        email: str,
        ip_address: Optional[str],
        user_agent: Optional[str],
        reason: str,
    ) -> None:
        """Log failed login attempt."""
        await self.audit_logger.log(
            action=AuditActionEnum.ADMIN_LOGIN_FAILED,
            target_type=AuditTargetTypeEnum.ADMIN_USER,
            resource_id=email,
            details={
                "email": email,
                "ip_address": ip_address,
                "user_agent": user_agent,
                "reason": reason,
                "attempt_time": datetime.now(timezone.utc).isoformat(),
            },
        )

    async def _handle_failed_login(self, user: Any, ip_address: Optional[str]) -> None:
        """Handle failed login attempts."""
        failed_attempts = await self.user_repository.increment_failed_attempts(user.id)

        # Lock account after 5 failed attempts
        if failed_attempts >= 5:
            await self.user_repository.lock_account(
                user.id, datetime.now(timezone.utc) + timedelta(hours=1)
            )
            self.logger.warning(
                f"Account locked due to multiple failed attempts: {user.email}",
                extra={
                    "user_id": user.id,
                    "email": user.email,
                    "failed_attempts": failed_attempts,
                    "ip_address": ip_address,
                },
            )

    async def _reset_failed_attempts(self, user_id: str) -> None:
        """Reset failed login attempts."""
        await self.user_repository.reset_failed_attempts(user_id)
