from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, List

from app.domain.org_users.entities import Invitation
from app.domain.enums import InvitationStatusEnum
from app.domain.org_users.exceptions import (
    InvalidInvitationDataError,
    OrgUserPermissionError,
)


class InvitationService:
    """Service for invitation-related business logic."""

    def generate_token(self) -> str:
        """Generate a secure invitation token."""
        return secrets.token_urlsafe(32)

    def is_expired(self, invitation: Invitation) -> bool:
        """Check if invitation is expired."""
        if invitation.expires_at is None:
            return False  # No expiration set
        return datetime.now(timezone.utc) > invitation.expires_at

    def can_be_accepted(self, invitation: Invitation) -> bool:
        """Check if invitation can be accepted."""
        return invitation.status == InvitationStatusEnum.PENDING.value and not self.is_expired(invitation)

    def get_invite_link(self, token: str, base_url: str, organization_id: int) -> str:
        """Generate complete invitation link with URL-encoded token.
        
        The link points to the frontend set-password page where users can
        set their password and accept the invitation in one step.
        """
        from urllib.parse import quote_plus

        # Remove trailing slash and add the endpoint
        base_url = base_url.rstrip("/")
        encoded_token = quote_plus(token)
        # Link to frontend set-password page (not API verify endpoint)
        return f"{base_url}/set-password?token={encoded_token}"

    def create_invite_email_data(
        self,
        invitation: Invitation,
        organization_name: str,
        invited_by_name: Optional[str],
        invite_link: str,
        personal_message: Optional[str],
    ) -> dict:
        """Create email template data for invitation."""
        return {
            "organization_name": organization_name,
            "invite_link": invite_link,
            "invited_by_name": invited_by_name,
            "personal_message": personal_message,
            "role": invitation.role,
            "expires_at": invitation.expires_at.isoformat()
            if invitation.expires_at
            else None,
        }

    def validate_invitation_data(
        self,
        email: str,
        role: str,
        permissions: List[str],
        expires_in_hours: int,
    ) -> None:
        """Validate invitation data."""
        if not email or "@" not in email:
            raise InvalidInvitationDataError("Valid email is required")

        if not role:
            raise InvalidInvitationDataError("Role is required")

        if expires_in_hours < 1 or expires_in_hours > 168:  # Max 7 days
            raise InvalidInvitationDataError(
                "Expiration must be between 1 and 168 hours"
            )

        # Validate permissions
        from app.domain.enums.organization import OrgUserPermissionEnum

        valid_permissions = [p.value for p in OrgUserPermissionEnum]
        for perm in permissions:
            if perm not in valid_permissions:
                raise OrgUserPermissionError(perm, reason="Invalid permission value")

    def calculate_expiration_time(self, hours: int) -> datetime:
        """Calculate expiration time from hours."""
        return datetime.now(timezone.utc) + timedelta(hours=hours)

    def can_be_reinvited(self, invitation: Invitation) -> bool:
        """Check if invitation can be re-invited."""
        return invitation.status in ["pending", "expired"] and invitation.email

    def generate_reinvite_token(self) -> str:
        """Generate a new token for re-invitation."""
        return self.generate_token()
