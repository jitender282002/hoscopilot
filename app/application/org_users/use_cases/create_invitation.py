from __future__ import annotations

from typing import Any
from typing import Optional

import opentelemetry.trace as trace
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.org_users.dto.request.invite import CreateInvitationDTO
from app.application.org_users.dto.response.invite_response import InvitationResponseDTO
from app.core.config import Settings
from app.domain.admin_users.services.email_service import EmailService
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.org_users.entities import OrgUser
from app.domain.org_users.events import event_invitation_created
from app.domain.org_users.exceptions import (
    OrgUserAlreadyExistsError,
    OrgUserDomainError,
)
from app.domain.org_users.repository.interfaces import OrgUserRepository
from app.domain.org_users.repository.invitation_interfaces import InvitationRepository
from app.domain.org_users.services.invitation_service import InvitationService
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.infrastructure.db.models.organization import OrganizationModel

tracer = trace.get_tracer(__name__)


class CreateInvitationUseCase:
    """Use case for creating organization invitations."""

    def __init__(
        self,
        invitation_repository: InvitationRepository,
        org_user_repository: OrgUserRepository,
        invitation_service: InvitationService,
        email_service: EmailService,
        unit_of_work: UnitOfWork,
        logger: Any,
        settings: Settings,
        audit_logger: Any,
    ) -> None:
        self._invitation_repository = invitation_repository
        self._org_user_repository = org_user_repository
        self._invitation_service = invitation_service
        self._email_service = email_service
        self._unit_of_work = unit_of_work
        self._logger = logger
        self._settings = settings
        self._audit_logger = audit_logger

    async def execute(
        self,
        dto: CreateInvitationDTO,
        organization_id: int,
        invited_by_id: Optional[int] = None,
        base_url: Optional[str] = None,
    ) -> InvitationResponseDTO:
        """Create and send an organization invitation."""
        with tracer.start_as_current_span("invitations.create") as span:
            span.set_attribute("organization_id", organization_id)
            span.set_attribute("email", str(dto.email))
            span.set_attribute("invited_by_id", invited_by_id)

            # Set default base_url from settings if not provided
            if base_url is None:
                base_url = self._settings.EFFECTIVE_ORG_FRONTEND_URL

            try:
                async with self._unit_of_work as uow:
                    # Validate invitation data
                    self._invitation_service.validate_invitation_data(
                        email=str(dto.email),
                        role=dto.role,
                        permissions=[p.value for p in dto.permissions]
                        if dto.permissions
                        else [],
                        expires_in_hours=dto.expires_in_hours,
                    )

                    # Check if user already exists in organization
                    existing_user = await self._org_user_repository.get_by_email(
                        email=dto.email, organization_id=organization_id
                    )
                    if existing_user:
                        raise OrgUserAlreadyExistsError(dto.email)

                    # Check for pending invitation
                    pending_invitation = (
                        await self._invitation_repository.get_by_email_and_org(
                            email=str(dto.email), organization_id=organization_id
                        )
                    )
                    if pending_invitation:
                        raise OrgUserDomainError(
                            f"Pending invitation already exists for {dto.email}"
                        )

                    # Get invited by user details
                    invited_by_user = None
                    final_invited_by_id = None
                    if invited_by_id:
                        invited_by_user = await self._org_user_repository.get_by_id(
                            invited_by_id
                        )
                        # Only set invited_by_id if the user exists in org_users
                        # (admin users won't be found in org_users table)
                        if invited_by_user:
                            final_invited_by_id = invited_by_id

                    # Generate token and create invitation
                    token = self._invitation_service.generate_token()
                    permissions = (
                        [p.value for p in dto.permissions] if dto.permissions else []
                    )

                    invitation = await self._invitation_repository.create(
                        email=str(dto.email),
                        role=dto.role,
                        organization_id=organization_id,
                        permissions=permissions,
                        invited_by=final_invited_by_id,
                        expires_in_hours=dto.expires_in_hours,
                    )

                    # Update invitation with generated token
                    invitation = await self._invitation_repository.update(
                        invitation_id=invitation.id, token=token
                    )

                    # Generate invite link
                    invite_link = self._invitation_service.get_invite_link(
                        token=invitation.token,
                        base_url=base_url,
                        organization_id=organization_id,
                    )

                    # Create audit event for invitation creation
                    invitation_event = event_invitation_created(
                        organization_id=organization_id,
                        invite_email=str(invitation.email),
                        invite_token=invitation.token,
                        expires_at=str(invitation.expires_at)
                        if invitation.expires_at
                        else None,
                        actor_id=invited_by_id,
                    )
                    uow.collect([invitation_event])

                    # Send invitation email
                    await self._send_invitation_email(
                        invitation=invitation,
                        organization_id=organization_id,
                        invited_by_user=invited_by_user,
                        invite_link=invite_link,
                        personal_message=dto.message,
                        session=uow.session,
                    )

                    # Log audit event
                    await self._audit_logger.log_event(
                        event_type="invitation_created",
                        user_id=str(invited_by_id) if invited_by_id else "system",
                        details={
                            "action": AuditActionEnum.CREATE,
                            "target_type": AuditTargetTypeEnum.INVITATION,
                            "organization_id": organization_id,
                            "email": str(dto.email),
                            "role": dto.role,
                        },
                    )

                    uow.collect([invitation_event])
                    # Commit happens automatically on context exit

                    span.set_status(trace.Status(trace.StatusCode.OK))
                    self._logger.info(
                        f"Created invitation for {dto.email} in organization {organization_id}",
                        extra={
                            "email": str(dto.email),
                            "organization_id": organization_id,
                            "invited_by_id": invited_by_id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )

                    return self._map_to_response(invitation, invited_by_user)

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                if not isinstance(e, (OrgUserAlreadyExistsError, OrgUserDomainError)):
                    self._logger.error(f"Failed to create invitation: {str(e)}")
                raise

    async def _send_invitation_email(
        self,
        invitation,
        organization_id: int,
        invited_by_user: Optional[OrgUser],
        invite_link: str,
        personal_message: Optional[str],
        session: AsyncSession,
    ) -> None:
        """Send invitation email."""
        # Use the existing session instead of creating a new unit of work
        org_query = select(OrganizationModel).where(
            OrganizationModel.id == organization_id
        )
        organization = await session.scalar(org_query)

        org_name = organization.name if organization else "Unknown Organization"
        invited_by_name = (
            f"{invited_by_user.name}" if invited_by_user else "System Administrator"
        )

        # Prepare email data
        email_data = self._invitation_service.create_invite_email_data(
            invitation=invitation,
            organization_name=org_name,
            invited_by_name=invited_by_name,
            invite_link=invite_link,
            personal_message=personal_message,
        )

        # Send email
        email_response = await self._email_service.send_invitation_email(
            email=str(invitation.email),
            invitation_url=invite_link,
            organization_name=org_name,
        )

        if not email_response.success:
            self._logger.error(
                f"Failed to send invitation email to {invitation.email}: {email_response.error_message}"
            )
        else:
            self._logger.info(
                f"Invitation email sent to {invitation.email}, message ID: {email_response.message_id}"
            )

    def _map_to_response(
        self, invitation, invited_by_user: Optional[OrgUser]
    ) -> InvitationResponseDTO:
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
            invited_by=(f"{invited_by_user.name}" if invited_by_user else None),
            organization_id=invitation.organization_id,
            organization_name=None,  # Will be populated if needed
        )
