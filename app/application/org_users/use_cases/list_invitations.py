from __future__ import annotations

from typing import Any
from typing import List

import opentelemetry.trace as trace

from app.application.org_users.dto.response.invite_response import (
    InvitationResponseDTO,
)
from app.domain.org_users.repository.invitation_interfaces import InvitationRepository
from app.domain.org_users.services.invitation_service import InvitationService
from app.domain.shared.interfaces import UnitOfWorkInterface as UnitOfWork

tracer = trace.get_tracer(__name__)


class ListInvitationsUseCase:
    """Use case for listing organization invitations."""

    def __init__(
        self,
        repository: InvitationRepository,
        invitation_service: InvitationService,
        unit_of_work: UnitOfWork,
        logger: Any,
    ):
        self._repository = repository
        self._invitation_service = invitation_service
        self._unit_of_work = unit_of_work
        self._logger = logger

    async def execute(
        self, organization_id: int, base_url: str
    ) -> List[InvitationResponseDTO]:
        """List all pending invitations for an organization."""
        with tracer.start_as_current_span("invitations.list") as span:
            span.set_attribute("organization_id", organization_id)

            try:
                # Get all pending invitations for the organization
                async with self._unit_of_work:
                    invitations = await self._repository.get_pending_by_organization(
                        organization_id
                    )
                span.set_attribute("result_count", len(invitations))

                # Convert to response DTOs
                invitation_responses = []
                for invitation in invitations:
                    # Generate invite link for each invitation
                    invite_link = self._invitation_service.get_invite_link(
                        token=invitation.token,
                        base_url=base_url,
                        organization_id=organization_id,
                    )

                    invitation_response = InvitationResponseDTO(
                        id=invitation.id,
                        email=invitation.email.value,  # Convert Email value object to string
                        role=invitation.role,
                        permissions=invitation.permissions or [],
                        status=invitation.status,
                        expires_at=invitation.expires_at.isoformat()
                        if invitation.expires_at
                        else None,
                        created_at=invitation.created_at.isoformat(),
                        invite_link=invite_link,
                        organization_id=organization_id,
                    )
                    invitation_responses.append(invitation_response)

                span.set_status(trace.Status(trace.StatusCode.OK))
                self._logger.info(
                    f"Retrieved {len(invitation_responses)} invitations for organization {organization_id}",
                    extra={
                        "organization_id": organization_id,
                        "count": len(invitation_responses),
                        "trace_id": span.get_span_context().trace_id,
                    },
                )
                return invitation_responses

            except Exception as e:
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                self._logger.error(
                    f"Failed to list invitations for organization {organization_id}: {str(e)}"
                )
                raise
