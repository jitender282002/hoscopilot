from __future__ import annotations

import asyncio
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from datetime import datetime
from typing import List, Dict, Any, Optional

import boto3
from botocore.exceptions import ClientError, NoCredentialsError, PartialCredentialsError

from app.domain.admin_users.services.email_service import (
    EmailService,
    EmailMessage,
    EmailResponse,
    EmailTemplate,
    EmailAttachment,
)

logger = logging.getLogger(__name__)


class SESEmailService(EmailService):
    """AWS SES implementation of EmailService."""

    def __init__(
        self,
        aws_region: str,
        from_email: str,
        from_name: Optional[str] = None,
        configuration_set: Optional[str] = None,
        aws_access_key_id: Optional[str] = None,
        aws_secret_access_key: Optional[str] = None,
        support_email: str = "support@acuron.ai",
        website_url: str = "https://acuron.ai",
        brand_name: str = "Acuron",
    ) -> None:
        self.aws_region = aws_region
        self.from_email = from_email
        self.from_name = from_name
        self.configuration_set = configuration_set
        self.support_email = support_email
        self.website_url = website_url
        self.brand_name = brand_name

        # Initialize boto3 SES client
        ses_config = {}
        if aws_access_key_id and aws_secret_access_key:
            ses_config.update(
                {
                    "aws_access_key_id": aws_access_key_id,
                    "aws_secret_access_key": aws_secret_access_key,
                }
            )

        try:
            self.ses_client = boto3.client("ses", region_name=aws_region, **ses_config)
            logger.info(f"SES client initialized for region: {aws_region}")
        except Exception as e:
            logger.error(f"Failed to initialize SES client: {e}")
            raise

    def _get_from_address(self, from_address: Optional[str] = None) -> str:
        """Get the full from address with name if provided."""
        if from_address:
            return from_address
        if self.from_name:
            return f"{self.from_name} <{self.from_email}>"
        return self.from_email

    def _build_raw_message(self, message: EmailMessage) -> bytes:
        """Build MIME message for send_raw_email (supports attachments)."""
        msg = MIMEMultipart()
        msg["Subject"] = message.subject
        msg["From"] = self._get_from_address(message.from_address)
        msg["To"] = ", ".join(message.to_addresses)
        if message.reply_to:
            msg["Reply-To"] = message.reply_to
        body = message.text_body or message.html_body or "Please see attachment(s)."
        msg.attach(MIMEText(body, "html" if message.html_body and not message.text_body else "plain", "utf-8"))
        if message.attachments:
            for att in message.attachments:
                part = MIMEApplication(att.content)
                part.add_header("Content-Type", att.content_type)
                part.add_header("Content-Disposition", "attachment", filename=att.filename)
                msg.attach(part)
        return msg.as_string().encode("utf-8")

    async def send_email(self, message: EmailMessage) -> EmailResponse:
        """Send email using AWS SES. Uses send_raw_email when attachments are present."""
        try:
            if message.attachments:
                raw = self._build_raw_message(message)
                response = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: self.ses_client.send_raw_email(
                        Source=self._get_from_address(message.from_address),
                        Destinations=message.to_addresses,
                        RawMessage={"Data": raw},
                    ),
                )
                logger.info(f"Email with attachment sent. Message ID: {response['MessageId']}")
                return EmailResponse(success=True, message_id=response["MessageId"], status_code=200)
            # No attachments: use simple send_email
            email_params = {
                "Source": self._get_from_address(message.from_address),
                "Destination": {"ToAddresses": message.to_addresses},
                "Message": {"Subject": {"Data": message.subject}, "Body": {}},
            }
            if message.cc_addresses:
                email_params["Destination"]["CcAddresses"] = message.cc_addresses
            if message.bcc_addresses:
                email_params["Destination"]["BccAddresses"] = message.bcc_addresses
            if message.html_body:
                email_params["Message"]["Body"]["Html"] = {"Data": message.html_body}
            if message.text_body:
                email_params["Message"]["Body"]["Text"] = {"Data": message.text_body}
            if message.reply_to:
                email_params["ReplyToAddresses"] = [message.reply_to]
            if self.configuration_set:
                email_params["ConfigurationSetName"] = self.configuration_set
            response = await asyncio.get_event_loop().run_in_executor(
                None, lambda: self.ses_client.send_email(**email_params)
            )
            logger.info(f"Email sent successfully. Message ID: {response['MessageId']}")
            return EmailResponse(
                success=True, message_id=response["MessageId"], status_code=200
            )

        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            error_message = e.response["Error"]["Message"]
            logger.error(
                f"SES ClientError: {error_code} - {error_message}",
                extra={
                    "error_code": error_code,
                    "error_message": error_message,
                    "to_addresses": message.to_addresses,
                    "from_address": self._get_from_address(message.from_address),
                }
            )
            # Common SES errors:
            # - MessageRejected: Email address not verified (if in sandbox mode)
            # - AccountSendingPausedException: Account sending is paused
            # - ConfigurationSetDoesNotExistException: Configuration set doesn't exist
            return EmailResponse(
                success=False,
                error_message=f"{error_code}: {error_message}",
                status_code=e.response.get("ResponseMetadata", {}).get(
                    "HTTPStatusCode", 500
                ),
            )
        except (NoCredentialsError, PartialCredentialsError) as e:
            logger.error(f"AWS credentials error: {e}")
            return EmailResponse(
                success=False,
                error_message="AWS credentials not configured properly",
                status_code=401,
            )
        except Exception as e:
            logger.error(f"Unexpected error sending email: {e}")
            return EmailResponse(success=False, error_message=str(e), status_code=500)

    async def send_template_email(
        self,
        template_name: EmailTemplate,
        to_addresses: List[str],
        template_data: Dict[str, Any],
        **kwargs,
    ) -> EmailResponse:
        """Send email using SES template."""
        try:
            # For now, fall back to regular email with template-based content
            # In a full implementation, you would use SES templates
            html_body, text_body, subject = self._generate_template_content(
                template_name, template_data
            )

            message = EmailMessage(
                to_addresses=to_addresses,
                subject=subject,
                html_body=html_body,
                text_body=text_body,
                from_address=kwargs.get("from_address"),
                reply_to=kwargs.get("reply_to"),
                cc_addresses=kwargs.get("cc_addresses"),
                bcc_addresses=kwargs.get("bcc_addresses"),
            )

            return await self.send_email(message)

        except Exception as e:
            logger.error(f"Error sending template email: {e}")
            return EmailResponse(success=False, error_message=str(e), status_code=500)

    async def send_password_reset_email(
        self, email: str, reset_url: str
    ) -> EmailResponse:
        """Send password reset email."""
        template_data = {
            "reset_url": reset_url,
            "support_email": self.support_email,
            "current_year": datetime.now().year,
            "brand_name": self.brand_name,
        }

        return await self.send_template_email(
            EmailTemplate.PASSWORD_RESET, [email], template_data
        )

    async def send_invitation_email(
        self, email: str, invitation_url: str, organization_name: str
    ) -> EmailResponse:
        """Send organization invitation email."""
        template_data = {
            "invitation_url": invitation_url,
            "organization_name": organization_name,
            "support_email": self.support_email,
            "current_year": datetime.now().year,
            "brand_name": self.brand_name,
        }

        return await self.send_template_email(
            EmailTemplate.INVITATION, [email], template_data
        )

    async def send_password_change_notification(
        self, email: str, user_name: str
    ) -> EmailResponse:
        """Send password change notification email."""
        template_data = {
            "user_name": user_name,
            "support_email": self.support_email,
            "current_year": datetime.now().year,
            "brand_name": self.brand_name,
        }

        return await self.send_template_email(
            EmailTemplate.PASSWORD_CHANGE_NOTIFICATION, [email], template_data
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
        """Send contact us form email."""
        logger.info(
            f"Sending contact us email to {to_email} from {contact_email} (name: {contact_name}, company: {company})"
        )
        
        template_data = {
            "contact_name": contact_name,
            "contact_email": contact_email,
            "company": company,
            "contact_number": contact_number,
            "notes": notes,
            "support_email": self.support_email,
            "current_year": datetime.now().year,
            "brand_name": self.brand_name,
        }

        # Use default from_email (verified in SES) and set reply_to to contact email
        # This ensures SES can send the email while allowing replies to go to the contact
        result = await self.send_template_email(
            EmailTemplate.CONTACT_US,
            [to_email],
            template_data,
            reply_to=contact_email,
            # Don't set from_address - use default verified SES email
        )
        
        if result.success:
            logger.info(
                f"Contact us email sent successfully to {to_email}. Message ID: {result.message_id}"
            )
        else:
            logger.error(
                f"Failed to send contact us email to {to_email}. Error: {result.error_message}"
            )
        
        return result

    async def send_contact_us_confirmation(
        self,
        to_email: str,
        contact_name: str,
    ) -> EmailResponse:
        """Send confirmation email to contact us form submitter."""
        logger.info(
            f"Sending contact us confirmation email to {to_email} (name: {contact_name})"
        )
        
        template_data = {
            "contact_name": contact_name,
            "support_email": self.support_email,
            "current_year": datetime.now().year,
            "brand_name": self.brand_name,
        }

        result = await self.send_template_email(
            EmailTemplate.CONTACT_US_CONFIRMATION,
            [to_email],
            template_data,
        )
        
        if result.success:
            logger.info(
                f"Contact us confirmation email sent successfully to {to_email}. Message ID: {result.message_id}"
            )
        else:
            logger.error(
                f"Failed to send contact us confirmation email to {to_email}. Error: {result.error_message}"
            )
        
        return result

    async def verify_email_identity(self, email: str) -> EmailResponse:
        """Verify email identity for SES."""
        try:
            response = await asyncio.get_event_loop().run_in_executor(
                None, lambda: self.ses_client.verify_email_identity(EmailAddress=email)
            )
            logger.info(f"Email identity verification initiated for: {email}")
            return EmailResponse(
                success=True, message_id=response.get("VerificationToken")
            )
        except ClientError as e:
            logger.error(f"Error verifying email identity: {e}")
            return EmailResponse(
                success=False,
                error_message=str(e),
                status_code=e.response.get("ResponseMetadata", {}).get(
                    "HTTPStatusCode", 500
                ),
            )

    async def verify_domain_identity(self, domain: str) -> EmailResponse:
        """Verify domain identity for SES."""
        try:
            response = await asyncio.get_event_loop().run_in_executor(
                None, lambda: self.ses_client.verify_domain_identity(Domain=domain)
            )
            logger.info(f"Domain identity verification initiated for: {domain}")
            return EmailResponse(
                success=True, message_id=response.get("VerificationToken")
            )
        except ClientError as e:
            logger.error(f"Error verifying domain identity: {e}")
            return EmailResponse(
                success=False,
                error_message=str(e),
                status_code=e.response.get("ResponseMetadata", {}).get(
                    "HTTPStatusCode", 500
                ),
            )

    async def get_send_quota(self) -> Dict[str, Any]:
        """Get SES send quota information."""
        try:
            response = await asyncio.get_event_loop().run_in_executor(
                None, lambda: self.ses_client.get_send_quota()
            )
            return {
                "max_24_hour_send": response["Max24HourSend"],
                "max_send_rate": response["MaxSendRate"],
                "sent_last_24_hours": response["SentLast24Hours"],
            }
        except ClientError as e:
            logger.error(f"Error getting send quota: {e}")
            return {}

    def _generate_template_content(
        self, template_name: EmailTemplate, template_data: Dict[str, Any]
    ) -> tuple[str, str, str]:
        """Generate HTML and text content from template."""

        if template_name == EmailTemplate.PASSWORD_RESET:
            subject = "Reset Your Password"
            html_body = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="utf-8">
                <title>Reset Your Password</title>
            </head>
            <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <div style="background-color: #f8f9fa; padding: 20px; border-radius: 5px;">
                    <h2 style="color: #333;">Reset Your Password</h2>
                    <p>Hello,</p>
                    <p>You requested to reset your password. Click the link below to reset it:</p>
                    <p>
                        <a href="{template_data['reset_url']}"
                           style="background-color: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">
                            Reset Password
                        </a>
                    </p>
                    <p>If you didn't request this password reset, please ignore this email.</p>
                    <p>Best regards,<br>The {self.brand_name} Team</p>
                    <hr>
                    <p style="font-size: 12px; color: #666;">
                        This email was sent by {self.brand_name}. If you have questions, contact us at {template_data['support_email']}.
                    </p>
                </div>
            </body>
            </html>
            """
            text_body = f"""
            Reset Your Password

            Hello,

            You requested to reset your password. Click the link below to reset it:

            {template_data['reset_url']}

            If you didn't request this password reset, please ignore this email.

            Best regards,
            The {self.brand_name} Team

            ---
            This email was sent by {self.brand_name}. If you have questions, contact us at {template_data['support_email']}.
            """

        elif template_name == EmailTemplate.INVITATION:
            subject = f"You're invited to join {template_data['organization_name']}"
            html_body = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="utf-8">
                <title>Organization Invitation</title>
            </head>
            <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <div style="background-color: #f8f9fa; padding: 20px; border-radius: 5px;">
                    <h2 style="color: #333;">You're Invited!</h2>
                    <p>Hello,</p>
                    <p>You've been invited to join <strong>{template_data['organization_name']}</strong> on Acuron.</p>
                    <p>Click the link below to accept the invitation:</p>
                    <p>
                        <a href="{template_data['invitation_url']}"
                           style="background-color: #28a745; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">
                            Accept Invitation
                        </a>
                    </p>
                    <p>This invitation will expire in 7 days.</p>
                    <p>Best regards,<br>The {self.brand_name} Team</p>
                    <hr>
                    <p style="font-size: 12px; color: #666;">
                        This email was sent by {self.brand_name}. If you have questions, contact us at {template_data['support_email']}.
                    </p>
                </div>
            </body>
            </html>
            """
            text_body = f"""
            You're Invited!

            Hello,

            You've been invited to join {template_data['organization_name']} on Acuron.

            Click the link below to accept the invitation:

            {template_data['invitation_url']}

            This invitation will expire in 7 days.

            Best regards,
            The {self.brand_name} Team

            ---
            This email was sent by {self.brand_name}. If you have questions, contact us at {template_data['support_email']}.
            """

        elif template_name == EmailTemplate.PASSWORD_CHANGE_NOTIFICATION:
            subject = "Your Password Has Been Changed"
            html_body = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="utf-8">
                <title>Password Change Notification</title>
            </head>
            <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <div style="background-color: #f8f9fa; padding: 20px; border-radius: 5px;">
                    <h2 style="color: #333;">Password Changed Successfully</h2>
                    <p>Hi {template_data['user_name']},</p>
                    <p>Your password has been successfully changed.</p>
                    <p>If you didn't make this change, please contact our support team immediately.</p>
                    <p>Best regards,<br>The {self.brand_name} Team</p>
                    <hr>
                    <p style="font-size: 12px; color: #666;">
                        This email was sent by {self.brand_name}. If you have questions, contact us at {template_data['support_email']}.
                    </p>
                </div>
            </body>
            </html>
            """
            text_body = f"""
            Password Changed Successfully

            Hi {template_data['user_name']},

            Your password has been successfully changed.

            If you didn't make this change, please contact our support team immediately.

            Best regards,
            The {self.brand_name} Team

            ---
            This email was sent by {self.brand_name}. If you have questions, contact us at {template_data['support_email']}.
            """

        elif template_name == EmailTemplate.CONTACT_US_CONFIRMATION:
            subject = f"Thank You for Contacting {self.brand_name}"
            html_body = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <title>Thank You for Contacting Us</title>
            </head>
            <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <div style="background-color: #f8f9fa; padding: 20px; border-radius: 5px;">
                    <h2 style="color: #333;">Thank You for Contacting Us!</h2>
                    <p>Hi {template_data['contact_name']},</p>
                    <p>We've received your message and appreciate you reaching out to us. Our team will review your inquiry and get back to you as soon as possible.</p>
                    <div style="background-color: white; padding: 15px; margin: 20px 0; border-left: 3px solid #28a745;">
                        <p style="margin: 0;"><strong>What happens next?</strong></p>
                        <ul style="margin: 10px 0; padding-left: 20px;">
                            <li>We'll review your message within 24 hours</li>
                            <li>Our team will respond to your inquiry</li>
                            <li>You'll receive a response at this email address</li>
                        </ul>
                    </div>
                    <p>If you have any urgent questions, please don't hesitate to reach out to us directly at {template_data['support_email']}.</p>
                    <p>Best regards,<br>The {self.brand_name} Team</p>
                    <hr style="margin: 20px 0;">
                    <p style="font-size: 12px; color: #666;">
                        This is an automated confirmation email. Please do not reply to this message.
                        If you need to contact us, please use {template_data['support_email']}.
                    </p>
                </div>
            </body>
            </html>
            """
            text_body = f"""
            Thank You for Contacting Us!

            Hi {template_data['contact_name']},

            We've received your message and appreciate you reaching out to us. Our team will review your inquiry and get back to you as soon as possible.

            What happens next?
            - We'll review your message within 24 hours
            - Our team will respond to your inquiry
            - You'll receive a response at this email address

            If you have any urgent questions, please don't hesitate to reach out to us directly at {template_data['support_email']}.

            Best regards,
            The {self.brand_name} Team

            ---
            This is an automated confirmation email. Please do not reply to this message.
            If you need to contact us, please use {template_data['support_email']}.
            """

        elif template_name == EmailTemplate.CONTACT_US:
            subject = f"Contact Us Form Submission from {template_data['contact_name']}"
            html_body = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <title>Contact Us Form Submission</title>
            </head>
            <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <div style="background-color: #f8f9fa; padding: 20px; border-radius: 5px;">
                    <h2 style="color: #333;">New Contact Us Form Submission</h2>
                    <div style="background-color: white; padding: 20px; margin-top: 20px; border-left: 3px solid #3498db;">
                        <div style="margin-bottom: 15px;">
                            <div style="font-weight: bold; color: #2c3e50; margin-bottom: 5px;">Name:</div>
                            <div style="padding: 10px; background-color: #f9f9f9;">{template_data['contact_name']}</div>
                        </div>
                        <div style="margin-bottom: 15px;">
                            <div style="font-weight: bold; color: #2c3e50; margin-bottom: 5px;">Email:</div>
                            <div style="padding: 10px; background-color: #f9f9f9;">
                                <a href="mailto:{template_data['contact_email']}">{template_data['contact_email']}</a>
                            </div>
                        </div>
                        <div style="margin-bottom: 15px;">
                            <div style="font-weight: bold; color: #2c3e50; margin-bottom: 5px;">Company:</div>
                            <div style="padding: 10px; background-color: #f9f9f9;">{template_data['company']}</div>
                        </div>
                        <div style="margin-bottom: 15px;">
                            <div style="font-weight: bold; color: #2c3e50; margin-bottom: 5px;">Contact Number:</div>
                            <div style="padding: 10px; background-color: #f9f9f9;">{template_data['contact_number']}</div>
                        </div>
                        <div style="margin-top: 20px;">
                            <div style="font-weight: bold; color: #2c3e50; margin-bottom: 5px;">Notes/Comments:</div>
                            <div style="padding: 10px; background-color: #f9f9f9; white-space: pre-wrap;">{template_data['notes']}</div>
                        </div>
                    </div>
                    <hr style="margin: 20px 0;">
                    <p style="font-size: 12px; color: #666;">
                        This email was sent from the Contact Us form on the {self.brand_name} website.
                        You can reply directly to this email to respond to {template_data['contact_name']}.
                    </p>
                </div>
            </body>
            </html>
            """
            text_body = f"""
            New Contact Us Form Submission

            Name: {template_data['contact_name']}
            Email: {template_data['contact_email']}
            Company: {template_data['company']}
            Contact Number: {template_data['contact_number']}

            Notes/Comments:
            {template_data['notes']}

            ---
            This email was sent from the Contact Us form on the {self.brand_name} website.
            You can reply directly to this email to respond to {template_data['contact_name']}.
            """

        else:
            subject = f"Notification from {self.brand_name}"
            html_body = f"<p>This is a notification from {self.brand_name}.</p>"
            text_body = f"This is a notification from {self.brand_name}."

        return html_body, text_body, subject


# Legacy compatibility class
class EmailServiceImpl(SESEmailService):
    """Legacy implementation for backward compatibility."""

    pass
