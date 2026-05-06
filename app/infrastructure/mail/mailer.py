"""
AWS SES Mailer Service

This module provides email sending functionality using AWS Simple Email Service (SES).
"""

import json
from pathlib import Path
from typing import List, Optional

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from loguru import logger

from app.core.config import Settings


class SESMailer:
    """AWS SES Mailer Service for sending emails"""

    def __init__(self, settings: Settings):
        """Initialize SES client with AWS credentials from settings"""
        if not settings.AWS_ACCESS_KEY_ID or not settings.AWS_SECRET_ACCESS_KEY:
            raise ValueError(
                "AWS credentials not configured. Please set AWS_ACCESS_KEY_ID and "
                "AWS_SECRET_ACCESS_KEY in your .env file or environment variables."
            )
        if not settings.AWS_SES_FROM_EMAIL:
            raise ValueError(
                "AWS SES from email not configured. Please set AWS_SES_FROM_EMAIL "
                "in your .env file or environment variables."
            )

        try:
            self.ses_client = boto3.client(
                "ses",
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_SES_REGION,
            )
            self.from_email = settings.AWS_SES_FROM_EMAIL
        except Exception as e:
            logger.error(f"Failed to initialize SES client: {e}")
            raise

    def send_email(
        self,
        to_emails: List[str],
        subject: str,
        body_text: Optional[str] = None,
        body_html: Optional[str] = None,
        cc_emails: Optional[List[str]] = None,
        bcc_emails: Optional[List[str]] = None,
        reply_to: Optional[List[str]] = None,
        charset: str = "UTF-8",
    ) -> dict:
        """
        Send an email using AWS SES

        Args:
            to_emails: List of recipient email addresses
            subject: Email subject line
            body_text: Plain text email body (optional if body_html is provided)
            body_html: HTML email body (optional if body_text is provided)
            cc_emails: List of CC email addresses (optional)
            bcc_emails: List of BCC email addresses (optional)
            reply_to: List of reply-to email addresses (optional)
            charset: Character encoding (default: UTF-8)

        Returns:
            dict: Response from SES with MessageId on success

        Raises:
            ClientError: If SES returns an error
            ValueError: If neither body_text nor body_html is provided
        """
        if not body_text and not body_html:
            raise ValueError("Either body_text or body_html must be provided")

        # Prepare destination
        destination = {"ToAddresses": to_emails}

        if cc_emails:
            destination["CcAddresses"] = cc_emails

        if bcc_emails:
            destination["BccAddresses"] = bcc_emails

        # Prepare message body
        message_body = {}
        if body_text:
            message_body["Text"] = {"Data": body_text, "Charset": charset}
        if body_html:
            message_body["Html"] = {"Data": body_html, "Charset": charset}

        # Prepare message
        message = {
            "Subject": {"Data": subject, "Charset": charset},
            "Body": message_body,
        }

        # Prepare email parameters
        email_params = {
            "Source": self.from_email,
            "Destination": destination,
            "Message": message,
        }

        if reply_to:
            email_params["ReplyToAddresses"] = reply_to

        try:
            logger.info(f"Sending email to {to_emails} with subject: {subject}")
            response = self.ses_client.send_email(**email_params)
            logger.info(f"Email sent successfully. MessageId: {response['MessageId']}")
            return {
                "success": True,
                "message_id": response["MessageId"],
                "message": "Email sent successfully",
            }
        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            error_message = e.response["Error"]["Message"]
            logger.error(f"AWS SES error ({error_code}): {error_message}")
            return {
                "success": False,
                "error_code": error_code,
                "message": error_message,
            }
        except BotoCoreError as e:
            logger.error(f"Boto core error: {str(e)}")
            return {"success": False, "error_code": "BotoCoreError", "message": str(e)}
        except Exception as e:
            logger.error(f"Unexpected error sending email: {str(e)}")
            return {"success": False, "error_code": "UnknownError", "message": str(e)}

    def send_templated_email(
        self,
        to_emails: List[str],
        template_name: str,
        template_data: dict,
        cc_emails: Optional[List[str]] = None,
        bcc_emails: Optional[List[str]] = None,
        reply_to: Optional[List[str]] = None,
    ) -> dict:
        """
        Send a templated email using AWS SES

        Args:
            to_emails: List of recipient email addresses
            template_name: Name of the SES template to use
            template_data: Dictionary of template data for variable substitution
            cc_emails: List of CC email addresses (optional)
            bcc_emails: List of BCC email addresses (optional)
            reply_to: List of reply-to email addresses (optional)

        Returns:
            dict: Response from SES with MessageId on success

        Raises:
            ClientError: If SES returns an error
        """
        # Prepare destination
        destination = {"ToAddresses": to_emails}

        if cc_emails:
            destination["CcAddresses"] = cc_emails

        if bcc_emails:
            destination["BccAddresses"] = bcc_emails

        # Prepare email parameters
        email_params = {
            "Source": self.from_email,
            "Template": template_name,
            "Destination": destination,
            "TemplateData": json.dumps(template_data),
        }

        if reply_to:
            email_params["ReplyToAddresses"] = reply_to

        try:
            logger.info(
                f"Sending templated email to {to_emails} using template: {template_name}"
            )
            response = self.ses_client.send_templated_email(**email_params)
            logger.info(
                f"Templated email sent successfully. MessageId: {response['MessageId']}"
            )
            return {
                "success": True,
                "message_id": response["MessageId"],
                "message": "Templated email sent successfully",
            }
        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            error_message = e.response["Error"]["Message"]
            logger.error(f"AWS SES error ({error_code}): {error_message}")
            return {
                "success": False,
                "error_code": error_code,
                "message": error_message,
            }
        except Exception as e:
            logger.error(f"Unexpected error sending templated email: {str(e)}")
            return {"success": False, "error_code": "UnknownError", "message": str(e)}

    def verify_email(self, email: str) -> dict:
        """
        Verify an email address with AWS SES

        Args:
            email: Email address to verify

        Returns:
            dict: Response indicating success or failure
        """
        try:
            logger.info(f"Verifying email address: {email}")
            response = self.ses_client.verify_email_identity(EmailAddress=email)
            logger.info(f"Verification email sent to {email}")
            return {
                "success": True,
                "message": f"Verification email sent to {email}",
                "response": response,
            }
        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            error_message = e.response["Error"]["Message"]
            logger.error(f"AWS SES error ({error_code}): {error_message}")
            return {
                "success": False,
                "error_code": error_code,
                "message": error_message,
            }
        except Exception as e:
            logger.error(f"Unexpected error verifying email: {str(e)}")
            return {"success": False, "error_code": "UnknownError", "message": str(e)}


# Lazy singleton instance
_mailer_instance = None


def get_mailer(settings: Settings) -> SESMailer:
    """
    Get the mailer instance (singleton pattern with lazy initialization)

    Returns:
        SESMailer: The mailer service instance
    """
    global _mailer_instance
    if _mailer_instance is None:
        _mailer_instance = SESMailer(settings)
    return _mailer_instance


def load_email_template(template_name: str, template_type: str = "html") -> str:
    """
    Load an email template from the templates directory

    Args:
        template_name: Name of the template file (without extension)
        template_type: Type of template - "html" or "txt" (default: "html")

    Returns:
        str: Template content

    Raises:
        FileNotFoundError: If template file doesn't exist
    """
    # Get the base directory (application directory)
    base_dir = Path(__file__).parent.parent.parent
    template_path = (
        base_dir
        / "application"
        / "templates"
        / "email"
        / f"{template_name}.{template_type}"
    )

    if not template_path.exists():
        raise FileNotFoundError(f"Template not found: {template_path}")

    return template_path.read_text(encoding="utf-8")
