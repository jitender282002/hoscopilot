from typing import Any, Optional

import opentelemetry.trace as trace
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.org_users.dto.response.invite_response import (
    InvitationResponseDTO,
)
from app.domain.admin_users.services.email_service import EmailService
from app.domain.enums.audit import AuditActionEnum, AuditTargetTypeEnum
from app.domain.org_users.entities import OrgUser
from app.domain.org_users.repository.interfaces import OrgUserRepository
from app.domain.org_users.repository.invitation_interfaces import InvitationRepository
from app.domain.org_users.services.invitation_service import InvitationService
from app.domain.shared.exceptions.base import DomainError
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork
from app.infrastructure.db.models.organization import OrganizationModel
from app.infrastructure.services.audit_logger import AuditLogger

tracer = trace.get_tracer(__name__)


class ReinviteUserError(DomainError):
    """Error raised when re-invitation fails."""

    pass


class InvitationNotFoundError(DomainError):
    """Error raised when invitation is not found."""

    pass


class InvitationCannotBeReinvitedError(DomainError):
    """Error raised when invitation cannot be re-invited."""

    pass


class ReinviteUserUseCase:
    """Use case for re-sending an organization invitation."""

    def __init__(
        self,
        repository: InvitationRepository,
        org_user_repository: OrgUserRepository,
        invitation_service: InvitationService,
        email_service: EmailService,
        unit_of_work: UnitOfWork,
        audit_logger: AuditLogger,
        logger: Any,
    ):
        self._repository = repository
        self._org_user_repository = org_user_repository
        self._invitation_service = invitation_service
        self._email_service = email_service
        self._unit_of_work = unit_of_work
        self._audit_logger = audit_logger
        self._logger = logger

    async def execute(
        self,
        invitation_id: int,
        organization_id: int,
        invited_by_id: int,
        base_url: str,
        expires_in_hours: int = 48,
    ) -> InvitationResponseDTO:
        """Re-send an organization invitation."""
        with tracer.start_as_current_span("invitations.reinvite") as span:
            span.set_attribute("invitation_id", invitation_id)
            span.set_attribute("organization_id", organization_id)
            span.set_attribute("invited_by_id", invited_by_id)

            try:
                async with self._unit_of_work:
                    # Get the invitation
                    invitation = await self._repository.get_by_id(invitation_id)
                    if not invitation:
                        span.set_attribute("found", False)
                        raise InvitationNotFoundError(
                            f"Invitation with ID {invitation_id} not found"
                        )

                    span.set_attribute("found", True)
                    span.set_attribute("email", invitation.email)

                    # Verify invitation belongs to the organization
                    if invitation.organization_id != organization_id:
                        raise InvitationNotFoundError(
                            f"Invitation does not belong to organization {organization_id}"
                        )

                    # Check if invitation can be re-invited
                    if not self._invitation_service.can_be_reinvited(invitation):
                        raise InvitationCannotBeReinvitedError(
                            f"Invitation cannot be re-invited. Current status: {invitation.status}"
                        )

                    # Generate new token and update invitation
                    new_token = self._invitation_service.generate_reinvite_token()

                    updated_invitation = await self._repository.reinvite(
                        invitation_id=invitation_id,
                        new_token=new_token,
                        expires_in_hours=expires_in_hours,
                    )

                    # Get invited by user details
                    invited_by_user = None
                    if invited_by_id:
                        invited_by_user = await self._org_user_repository.get_by_id(
                            invited_by_id
                        )

                    # Generate new invite link
                    invite_link = self._invitation_service.get_invite_link(
                        token=new_token,
                        base_url=base_url,
                        organization_id=organization_id,
                    )

                    # Send invitation email
                    await self._send_invitation_email(
                        invitation=updated_invitation,
                        organization_id=organization_id,
                        invited_by_user=invited_by_user,
                        invite_link=invite_link,
                        personal_message=None,  # Re-invites don't carry a new message
                        session=self._unit_of_work.session,
                    )

                if not updated_invitation:
                    raise ReinviteUserError("Failed to re-invite invitation")

                # Create audit event for re-invitation
                await self._audit_logger.log_event(
                    event_type=f"invitation_{AuditActionEnum.INVITE_RESENT.value}",
                    user_id=str(invited_by_id),
                    details={
                        "action": AuditActionEnum.INVITE_RESENT.value,
                        "target_type": AuditTargetTypeEnum.INVITATION.value,
                        "resource_type": "invitation",
                        "resource_id": str(invitation_id),
                        "email": invitation.email,
                        "role": invitation.role,
                        "organization_id": organization_id,
                        "invited_by_id": invited_by_id,
                        "invite_link": invite_link,
                        "expires_at": updated_invitation.expires_at.isoformat()
                        if updated_invitation.expires_at
                        else None,
                    },
                )

                span.set_status(trace.Status(trace.StatusCode.OK))
                self._logger.info(
                    f"Re-sent invitation for {invitation.email} in organization {organization_id}",
                    extra={
                        "invitation_id": invitation_id,
                        "email": invitation.email,
                        "organization_id": organization_id,
                        "invited_by_id": invited_by_id,
                        "trace_id": span.get_span_context().trace_id,
                    },
                )

                return InvitationResponseDTO(
                    id=updated_invitation.id,
                    email=updated_invitation.email.value,  # Convert Email value object to string
                    role=updated_invitation.role,
                    permissions=updated_invitation.permissions or [],
                    status=updated_invitation.status,
                    expires_at=updated_invitation.expires_at.isoformat()
                    if updated_invitation.expires_at
                    else None,
                    created_at=updated_invitation.created_at.isoformat(),
                    invite_link=invite_link,
                    organization_id=organization_id,
                )

            except (InvitationNotFoundError, InvitationCannotBeReinvitedError):
                span.set_status(
                    trace.Status(trace.StatusCode.ERROR, "Invitation error")
                )
                raise
            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self._logger.error(
                    f"Failed to re-invite invitation {invitation_id}: {str(e)}"
                )
                raise ReinviteUserError(f"Failed to re-invite: {str(e)}")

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
