from __future__ import annotations

import logging
from typing import List, Dict, Any

from app.domain.admin_users.services.email_service import (
    EmailService,
    EmailMessage,
    EmailResponse,
    EmailTemplate,
)

logger = logging.getLogger(__name__)


class MockEmailService(EmailService):
    """Mock email service for development and testing."""

    def __init__(self) -> None:
        self.sent_emails: List[Dict[str, Any]] = []
        logger.info("Mock email service initialized")

    async def send_email(self, message: EmailMessage) -> EmailResponse:
        """Mock send email - logs and stores email data."""
        email_data = {
            "to": message.to_addresses,
            "cc": message.cc_addresses,
            "bcc": message.bcc_addresses,
            "subject": message.subject,
            "html_body": message.html_body,
            "text_body": message.text_body,
            "reply_to": message.reply_to,
            "from_address": message.from_address,
            "timestamp": "2025-12-01T10:30:00Z",  # Mock timestamp
        }

        self.sent_emails.append(email_data)

        logger.info(f"Mock email sent to {message.to_addresses}: {message.subject}")
        logger.debug(f"Email content: {email_data}")

        return EmailResponse(
            success=True, message_id=f"mock-{len(self.sent_emails)}", status_code=200
        )

    async def send_template_email(
        self,
        template_name: EmailTemplate,
        to_addresses: List[str],
        template_data: Dict[str, Any],
        **kwargs,
    ) -> EmailResponse:
        """Mock send template email."""
        email_data = {
            "template": template_name.value,
            "to": to_addresses,
            "template_data": template_data,
            "kwargs": kwargs,
            "timestamp": "2025-12-01T10:30:00Z",
        }

        self.sent_emails.append(email_data)

        logger.info(
            f"Mock template email sent to {to_addresses} using template {template_name.value}"
        )
        logger.debug(f"Template data: {template_data}")

        return EmailResponse(
            success=True,
            message_id=f"mock-template-{len(self.sent_emails)}",
            status_code=200,
        )

    async def send_password_reset_email(
        self, email: str, reset_url: str
    ) -> EmailResponse:
        """Mock send password reset email."""
        email_data = {
            "type": "password_reset",
            "to": [email],
            "reset_url": reset_url,
            "timestamp": "2025-12-01T10:30:00Z",
        }

        self.sent_emails.append(email_data)

        logger.info(f"Mock password reset email sent to {email}")
        logger.debug(f"Reset URL: {reset_url}")

        return EmailResponse(
            success=True,
            message_id=f"mock-password-reset-{len(self.sent_emails)}",
            status_code=200,
        )

    async def send_invitation_email(
        self, email: str, invitation_url: str, organization_name: str
    ) -> EmailResponse:
        """Mock send invitation email."""
        email_data = {
            "type": "invitation",
            "to": [email],
            "invitation_url": invitation_url,
            "organization_name": organization_name,
            "timestamp": "2025-12-01T10:30:00Z",
        }

        self.sent_emails.append(email_data)

        logger.info(f"Mock invitation email sent to {email} for {organization_name}")
        logger.debug(f"Invitation URL: {invitation_url}")

        return EmailResponse(
            success=True,
            message_id=f"mock-invitation-{len(self.sent_emails)}",
            status_code=200,
        )

    async def send_password_change_notification(
        self, email: str, user_name: str
    ) -> EmailResponse:
        """Mock send password change notification email."""
        email_data = {
            "type": "password_change_notification",
            "to": [email],
            "user_name": user_name,
            "timestamp": "2025-12-01T10:30:00Z",
        }

        self.sent_emails.append(email_data)

        logger.info(
            f"Mock password change notification sent to {email} for user {user_name}"
        )

        return EmailResponse(
            success=True,
            message_id=f"mock-password-change-{len(self.sent_emails)}",
            status_code=200,
        )

    async def send_contact_us_email(
        self,
        to_email: str,
        contact_name: str,
        contact_email: str,
        company: str,
        contact_number: str,
        notes: str,
    ) -> EmailResponse:
        """Mock send contact us email."""
        email_data = {
            "type": "contact_us",
            "to": [to_email],
            "contact_name": contact_name,
            "contact_email": contact_email,
            "company": company,
            "contact_number": contact_number,
            "notes": notes,
            "timestamp": "2025-12-01T10:30:00Z",
        }

        self.sent_emails.append(email_data)

        logger.info(
            f"Mock contact us email sent to {to_email} from {contact_name} ({contact_email})"
        )
        logger.debug(f"Contact details: {email_data}")

        return EmailResponse(
            success=True,
            message_id=f"mock-contact-us-{len(self.sent_emails)}",
            status_code=200,
        )

    async def send_contact_us_confirmation(
        self,
        to_email: str,
        contact_name: str,
    ) -> EmailResponse:
        """Mock send contact us confirmation email."""
        email_data = {
            "type": "contact_us_confirmation",
            "to": [to_email],
            "contact_name": contact_name,
            "timestamp": "2025-12-01T10:30:00Z",
        }

        self.sent_emails.append(email_data)

        logger.info(
            f"Mock contact us confirmation email sent to {to_email} for {contact_name}"
        )
        logger.debug(f"Confirmation email data: {email_data}")

        return EmailResponse(
            success=True,
            message_id=f"mock-contact-us-confirmation-{len(self.sent_emails)}",
            status_code=200,
        )

    async def verify_email_identity(self, email: str) -> EmailResponse:
        """Mock verify email identity."""
        logger.info(f"Mock email identity verification for: {email}")
        return EmailResponse(
            success=True, message_id="mock-verification-token", status_code=200
        )

    async def verify_domain_identity(self, domain: str) -> EmailResponse:
        """Mock verify domain identity."""
        logger.info(f"Mock domain identity verification for: {domain}")
        return EmailResponse(
            success=True, message_id="mock-domain-verification-token", status_code=200
        )

    async def get_send_quota(self) -> Dict[str, Any]:
        """Mock get send quota information."""
        return {"max_24_hour_send": 1000, "max_send_rate": 10, "sent_last_24_hours": 42}

    def clear_sent_emails(self) -> None:
        """Clear stored sent emails (useful for testing)."""
        self.sent_emails.clear()
        logger.info("Mock email history cleared")

    def get_sent_emails(self) -> List[Dict[str, Any]]:
        """Get list of sent emails (useful for testing)."""
        return self.sent_emails.copy()
