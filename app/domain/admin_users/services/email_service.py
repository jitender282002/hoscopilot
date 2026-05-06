from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Protocol, List, Dict, Any, Optional, runtime_checkable


class EmailTemplate(Enum):
    PASSWORD_RESET = "password_reset"
    EMAIL_VERIFICATION = "email_verification"
    INVITATION = "invitation"
    PASSWORD_CHANGE_NOTIFICATION = "password_change_notification"
    ACCOUNT_ACTIVATION = "account_activation"
    ACCOUNT_DEACTIVATION = "account_deactivation"
    CONTACT_US = "contact_us"
    CONTACT_US_CONFIRMATION = "contact_us_confirmation"


@dataclass
class EmailAttachment:
    filename: str
    content_type: str
    content: bytes
    content_id: Optional[str] = None


@dataclass
class EmailMessage:
    to_addresses: List[str]
    subject: str
    cc_addresses: Optional[List[str]] = None
    bcc_addresses: Optional[List[str]] = None
    html_body: Optional[str] = None
    text_body: Optional[str] = None
    template_name: Optional[EmailTemplate] = None
    template_data: Optional[Dict[str, Any]] = None
    attachments: Optional[List[EmailAttachment]] = None
    reply_to: Optional[str] = None
    from_address: Optional[str] = None


@dataclass
class EmailResponse:
    success: bool
    message_id: Optional[str] = None
    error_message: Optional[str] = None
    status_code: Optional[int] = None


@runtime_checkable
class EmailService(Protocol):
    """Protocol for email service - to be injected."""

    async def send_email(self, message: EmailMessage) -> EmailResponse:
        """Send email using AWS SES."""
        ...

    async def send_template_email(
        self,
        template_name: EmailTemplate,
        to_addresses: List[str],
        template_data: Dict[str, Any],
        **kwargs,
    ) -> EmailResponse:
        """Send email using SES template."""
        ...

    async def send_password_reset_email(
        self, email: str, reset_url: str
    ) -> EmailResponse:
        """Send password reset email."""
        ...

    async def send_invitation_email(
        self, email: str, invitation_url: str, organization_name: str
    ) -> EmailResponse:
        """Send organization invitation email."""
        ...

    async def send_password_change_notification(
        self, email: str, user_name: str
    ) -> EmailResponse:
        """Send password change notification email."""
        ...

    async def send_contact_us_email(
        self,
        to_email: str,
        contact_name: str,
        contact_email: str,
        company: str,
        contact_number: str,
        notes: str,
    ) -> EmailResponse:
        """Send contact us form email."""
        ...

    async def send_contact_us_confirmation(
        self,
        to_email: str,
        contact_name: str,
    ) -> EmailResponse:
        """Send confirmation email to contact us form submitter."""
        ...

    async def verify_email_identity(self, email: str) -> EmailResponse:
        """Verify email identity for SES."""
        ...

    async def verify_domain_identity(self, domain: str) -> EmailResponse:
        """Verify domain identity for SES."""
        ...

    async def get_send_quota(self) -> Dict[str, Any]:
        """Get SES send quota information."""
        ...
