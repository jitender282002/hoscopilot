from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.application.org_users.dto.request.invite import AcceptInvitationDTO
from app.application.org_users.dto.response.invite_response import (
    AcceptInvitationResponseDTO,
    InvitationResponseDTO,
)
from app.application.org_users.dto.response.org_user_response import OrgUserResponseDTO
from app.core.security import Argon2PasswordService
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.enums import InvitationStatusEnum
from app.domain.enums.organization import (
    OrgUserRoleEnum,
    OrgUserPermissionEnum,
)
from app.domain.org_users.entities import OrgUser
from app.domain.org_users.events import event_invitation_accepted
from app.domain.org_users.exceptions import (
    OrgUserAlreadyExistsError,
    OrgUserDomainError,
)
from app.domain.org_users.repository.interfaces import OrgUserRepository
from app.domain.org_users.repository.invitation_interfaces import InvitationRepository
from app.domain.org_users.services.invitation_service import InvitationService
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.domain.shared.value_objects.email import Email
from app.domain.shared.value_objects.username import Username

tracer = trace.get_tracer(__name__)


class AcceptInvitationUseCase:
    """Use case for accepting organization invitations and creating user accounts."""

    def __init__(
        self,
        invitation_repository: InvitationRepository,
        org_user_repository: OrgUserRepository,
        invitation_service: InvitationService,
        password_service: Argon2PasswordService,
        unit_of_work: UnitOfWork,
        logger: Any,
        audit_logger: Any,
    ) -> None:
        self._invitation_repository = invitation_repository
        self._org_user_repository = org_user_repository
        self._invitation_service = invitation_service
        self._password_service = password_service
        self._unit_of_work = unit_of_work
        self._logger = logger
        self._audit_logger = audit_logger

    async def execute(self, dto: AcceptInvitationDTO) -> AcceptInvitationResponseDTO:
        """Accept an invitation and create user account."""
        with tracer.start_as_current_span("invitations.accept") as span:
            span.set_attribute(
                "token_prefix", dto.token[:8] + "..." if dto.token else None
            )

            try:
                async with self._unit_of_work as uow:
                    # Find invitation by token
                    invitation = await self._invitation_repository.get_by_token(
                        dto.token
                    )

                    if not invitation:
                        self._logger.warning(
                            "Invitation not found for token",
                            extra={
                                "token": dto.token[:8] + "..." if dto.token else None,
                                "trace_id": span.get_span_context().trace_id,
                            },
                        )
                        raise OrgUserDomainError(
                            "The invitation token is invalid or has expired",
                            code="INVALID_INVITATION_TOKEN",
                        )

                    span.set_attribute("organization_id", invitation.organization_id)
                    span.set_attribute("email", invitation.email)

                    # Check if invitation can be accepted
                    if not self._invitation_service.can_be_accepted(invitation):
                        if invitation.status == "accepted":
                            self._logger.warning(
                                "Attempted to accept already accepted invitation",
                                extra={
                                    "email": invitation.email,
                                    "token": dto.token[:8] + "...",
                                    "trace_id": span.get_span_context().trace_id,
                                },
                            )
                            raise OrgUserDomainError(
                                "This invitation has already been accepted",
                                code="INVITATION_ALREADY_ACCEPTED",
                            )
                        elif invitation.status == InvitationStatusEnum.EXPIRED.value:
                            self._logger.warning(
                                "Attempted to accept expired invitation",
                                extra={
                                    "email": invitation.email,
                                    "token": dto.token[:8] + "...",
                                    "expires_at": str(invitation.expires_at)
                                    if invitation.expires_at
                                    else None,
                                    "trace_id": span.get_span_context().trace_id,
                                },
                            )
                            raise OrgUserDomainError(
                                "This invitation has expired", code="INVITATION_EXPIRED"
                            )
                        elif invitation.status == "revoked":
                            self._logger.warning(
                                "Attempted to accept revoked invitation",
                                extra={
                                    "email": invitation.email,
                                    "token": dto.token[:8] + "...",
                                    "trace_id": span.get_span_context().trace_id,
                                },
                            )
                            raise OrgUserDomainError(
                                "This invitation has been revoked",
                                code="INVITATION_REVOKED",
                            )
                        else:
                            self._logger.warning(
                                "Attempted to accept invalid invitation",
                                extra={
                                    "email": invitation.email,
                                    "status": invitation.status,
                                    "token": dto.token[:8] + "...",
                                    "trace_id": span.get_span_context().trace_id,
                                },
                            )
                            raise OrgUserDomainError(
                                "This invitation is no longer valid",
                                code="INVITATION_INVALID",
                            )

                    # Check if invitation is expired
                    if self._invitation_service.is_expired(invitation):
                        # Mark as expired
                        await self._invitation_repository.mark_as_expired()

                        # Commit happens automatically on context exit
                        self._logger.warning(
                            "Invitation expired during acceptance",
                            extra={
                                "email": invitation.email,
                                "token": dto.token[:8] + "...",
                                "expires_at": str(invitation.expires_at)
                                if invitation.expires_at
                                else None,
                                "trace_id": span.get_span_context().trace_id,
                            },
                        )
                        raise OrgUserDomainError(
                            "This invitation has expired", code="INVITATION_EXPIRED"
                        )

                    # Check if username is already taken in the organization
                    existing_user_by_username = (
                        await self._org_user_repository.get_by_username(
                            username=dto.username,
                            organization_id=invitation.organization_id,
                        )
                    )
                    if existing_user_by_username:
                        raise OrgUserAlreadyExistsError(
                            f"Username '{dto.username}' is already taken"
                        )

                    # Check if user already exists (shouldn't happen with pending invitation, but double-check)
                    existing_user = await self._org_user_repository.get_by_email(
                        email=invitation.email.value,
                        organization_id=invitation.organization_id,
                    )
                    if existing_user:
                        raise OrgUserAlreadyExistsError(
                            f"User with email {invitation.email} already exists"
                        )

                    # Create the user account
                    user = await self._create_user_from_invitation(
                        invitation=invitation,
                        dto=dto,
                    )

                    # Create audit event for invitation acceptance
                    invitation_event = event_invitation_accepted(
                        organization_id=invitation.organization_id,
                        invite_email=invitation.email,
                        invite_token=invitation.token,
                        user_id=user.id,
                        actor_id=user.id,  # Self-acceptance
                    )
                    uow.collect([invitation_event])

                    # Mark invitation as accepted
                    await self._invitation_repository.mark_as_accepted(invitation.token)

                    # Log audit event via central logger
                    await self._audit_logger.log_event(
                        event_type="invitation_accepted",
                        user_id=str(user.id)
                        if hasattr(user, "id")
                        else "unknown",  # The user is just created
                        details={
                            "action": AuditActionEnum.CREATE,
                            "target_type": AuditTargetTypeEnum.ORG_USER,
                            "resource_id": str(user.id)
                            if hasattr(user, "id")
                            else None,
                            "organization_id": invitation.organization_id,
                            "email": invitation.email,
                            "role": invitation.role,
                        },
                    )

                    # Commit happens automatically on context exit

                    span.set_status(trace.Status(trace.StatusCode.OK))
                    self._logger.info(
                        f"Accepted invitation for {invitation.email} and created user account",
                        extra={
                            "email": invitation.email,
                            "user_id": str(user.id) if hasattr(user, "id") else None,
                            "organization_id": invitation.organization_id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )

                    return AcceptInvitationResponseDTO(
                        user=self._map_user_to_response(user).model_dump(),
                        invitation=self._map_to_response(invitation),
                        message="Invitation accepted successfully. Your account has been created.",
                    )

            except Exception as e:
                # Note: uow might be managed by context manager, but if we want to be safe we can explicit rollback if needed
                # But 'async with' usually handles rollback on error.
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                if not isinstance(e, (OrgUserDomainError, OrgUserAlreadyExistsError)):
                    self._logger.error(f"Failed to accept invitation: {str(e)}")
                raise

    async def _create_user_from_invitation(
        self, invitation, dto: AcceptInvitationDTO
    ) -> OrgUser:
        """Create user account from invitation data."""
        # Hash the password
        hashed_password = self._password_service.hash(dto.password)

        # Create value objects
        email_vo = Email(invitation.email.value)
        username_vo = Username(dto.username)

        # Convert strings to Enums
        role_enum = OrgUserRoleEnum(invitation.role)
        permission_enums = [
            OrgUserPermissionEnum(p) for p in (invitation.permissions or [])
        ]

        # Create user entity
        user, event = OrgUser.create(
            email=email_vo,
            username=username_vo,
            name=dto.name,
            password=hashed_password,
            organization_id=invitation.organization_id,
            role=role_enum,
            permissions=permission_enums,
        )

        # Collect event
        self._unit_of_work.collect([event])

        # Save to database
        created_user = await self._org_user_repository.create(user)
        
        # Set user status to ACTIVE after accepting invitation
        from app.domain.enums.organization import OrgUserStatusEnum
        active_user = created_user.patch(status=OrgUserStatusEnum.ACTIVE)
        updated_user = await self._org_user_repository.update(active_user)
        
        return updated_user

    def _map_user_to_response(self, user: OrgUser) -> OrgUserResponseDTO:
        """Map user to response DTO."""
        return OrgUserResponseDTO(
            id=user.id,
            email=str(user.email),
            name=user.name,
            username=str(user.username),
            organization_id=user.organization_id,
            role=user.role,
            permissions=[p.value for p in user.permissions] if user.permissions else [],
            status=user.status,
            is_active=user.is_active,
            created_at=user.created_at,
            updated_at=user.updated_at,
            last_login_at=user.last_login_at,
        )

    def _map_to_response(self, invitation) -> InvitationResponseDTO:
        """Map invitation to response DTO."""
        return InvitationResponseDTO(
            id=invitation.id,
            email=invitation.email.value,  # Convert Email value object to string
            role=invitation.role,
            permissions=invitation.permissions or [],
            status=invitation.status,
            created_at=invitation.created_at.isoformat(),
            expires_at=invitation.expires_at.isoformat()
            if invitation.expires_at
            else None,
            accepted_at=invitation.accepted_at.isoformat()
            if invitation.accepted_at
            else None,
            invited_by=None,  # Will be populated if needed
            organization_id=invitation.organization_id,
            organization_name=None,  # Will be populated if needed
        )
