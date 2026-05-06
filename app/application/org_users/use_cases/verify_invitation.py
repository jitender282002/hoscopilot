from __future__ import annotations

from typing import Any
from typing import Optional

import opentelemetry.trace as trace

from app.application.org_users.dto.request.invite import VerifyInvitationDTO
from app.application.org_users.dto.response.invite_response import (
    VerifyInvitationResponseDTO,
    InvitationResponseDTO,
)
from app.core.config import Settings
from app.domain.enums import InvitationStatusEnum
from app.domain.org_users.repository.invitation_interfaces import InvitationRepository
from app.domain.org_users.services.invitation_service import InvitationService
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class VerifyInvitationUseCase:
    """Use case for verifying organization invitations."""

    def __init__(
        self,
        invitation_repository: InvitationRepository,
        invitation_service: InvitationService,
        unit_of_work: UnitOfWork,
        logger: Any,
        settings: Settings,
    ) -> None:
        self._invitation_repository = invitation_repository
        self._invitation_service = invitation_service
        self._unit_of_work = unit_of_work
        self._logger = logger
        self._settings = settings

    async def execute(
        self, dto: VerifyInvitationDTO, base_url: Optional[str] = None
    ) -> VerifyInvitationResponseDTO:
        """Verify an invitation token."""
        with tracer.start_as_current_span("invitations.verify") as span:
            span.set_attribute(
                "token_prefix", dto.token[:8] + "..." if dto.token else None
            )

            # Set default base_url from settings if not provided
            if base_url is None:
                base_url = self._settings.EFFECTIVE_ORG_FRONTEND_URL

            try:
                async with self._unit_of_work as uow:
                    # Find invitation by token
                    invitation = await self._invitation_repository.get_by_token(
                        dto.token
                    )

                    if not invitation:
                        span.set_attribute("found", False)
                        return VerifyInvitationResponseDTO(
                            valid=False,
                            invitation=None,
                            message="Invalid invitation token",
                            invite_link=None,
                        )

                    span.set_attribute("found", True)
                    span.set_attribute("organization_id", invitation.organization_id)
                    span.set_attribute("email", invitation.email)

                    # Check if invitation can be accepted
                    if not self._invitation_service.can_be_accepted(invitation):
                        if invitation.status == "accepted":
                            message = "Invitation has already been accepted"
                        elif invitation.status == InvitationStatusEnum.EXPIRED.value:
                            message = "Invitation has expired"
                        elif invitation.status == "revoked":
                            message = "Invitation has been revoked"
                        else:
                            message = "Invitation is no longer valid"

                        return VerifyInvitationResponseDTO(
                            valid=False,
                            invitation=self._map_to_response(invitation),
                            message=message,
                            invite_link=None,
                        )

                    # Check if invitation is expired
                    if self._invitation_service.is_expired(invitation):
                        # Mark as expired
                        await self._invitation_repository.mark_as_expired()
                        # Commit happens automatically on context exit

                        return VerifyInvitationResponseDTO(
                            valid=False,
                            invitation=self._map_to_response(invitation),
                            message="Invitation has expired",
                            invite_link=None,
                        )

                    # Generate invite link
                    invite_link = self._invitation_service.get_invite_link(
                        token=invitation.token,
                        base_url=base_url,
                        organization_id=invitation.organization_id,
                    )

                    span.set_status(trace.Status(trace.StatusCode.OK))
                    self._logger.info(
                        f"Verified invitation for {invitation.email} in organization {invitation.organization_id}",
                        extra={
                            "email": invitation.email,
                            "organization_id": invitation.organization_id,
                            "trace_id": span.get_span_context().trace_id,
                        },
                    )

                    return VerifyInvitationResponseDTO(
                        valid=True,
                        invitation=self._map_to_response(invitation),
                        message="Invitation is valid",
                        invite_link=invite_link,
                    )

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self._logger.error(f"Failed to verify invitation: {str(e)}")
                raise

    @staticmethod
    def _map_to_response(invitation) -> InvitationResponseDTO:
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
