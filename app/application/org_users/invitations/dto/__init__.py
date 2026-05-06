"""DTOs for Invitation module."""

from .request import (
    CreateInvitationDTO,
    UpdateInvitationDTO,
    GetInvitationDTO,
    ListInvitationsDTO,
    DeleteInvitationDTO,
    AcceptInvitationDTO,
    RejectInvitationDTO,
    ResendInvitationDTO,
    CancelInvitationDTO,
)

from .response import (
    InvitationResponseDTO,
    InvitationListResponseDTO,
    CreateInvitationResponseDTO,
    UpdateInvitationResponseDTO,
    DeleteInvitationResponseDTO,
    AcceptInvitationResponseDTO,
    RejectInvitationResponseDTO,
    ResendInvitationResponseDTO,
    CancelInvitationResponseDTO,
    InvitationStatsResponseDTO,
)

__all__ = [
    # Request DTOs
    "CreateInvitationDTO",
    "UpdateInvitationDTO",
    "GetInvitationDTO",
    "ListInvitationsDTO",
    "DeleteInvitationDTO",
    "AcceptInvitationDTO",
    "RejectInvitationDTO",
    "ResendInvitationDTO",
    "CancelInvitationDTO",
    # Response DTOs
    "InvitationResponseDTO",
    "InvitationListResponseDTO",
    "CreateInvitationResponseDTO",
    "UpdateInvitationResponseDTO",
    "DeleteInvitationResponseDTO",
    "AcceptInvitationResponseDTO",
    "RejectInvitationResponseDTO",
    "ResendInvitationResponseDTO",
    "CancelInvitationResponseDTO",
    "InvitationStatsResponseDTO",
]
