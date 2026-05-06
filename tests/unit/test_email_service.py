from __future__ import annotations

from unittest.mock import Mock, patch

import pytest

from app.core.config import Settings
from app.domain.admin_users.services.email_service import (
    EmailMessage,
    EmailTemplate,
)
from app.infrastructure.email.email_factory import create_email_service
from app.infrastructure.email.email_service import SESEmailService
from app.infrastructure.email.mock_email_service import MockEmailService


class TestEmailServiceFactory:
    """Test cases for email service factory."""

    @pytest.mark.asyncio
    async def test_create_email_service_disabled(self):
        """Test creating email service when disabled."""
        settings = Settings(
            EMAIL_ENABLED=False,
            EMAIL_SERVICE_PROVIDER="ses",
            JWT_PRIVATE_KEY="dummy",
            JWT_PUBLIC_KEY="dummy",
        )

        service = create_email_service(settings)
        assert isinstance(service, MockEmailService)

    @pytest.mark.asyncio
    async def test_create_email_service_development_suppressed(self):
        """Test creating email service in development with suppression."""
        settings = Settings(
            EMAIL_ENABLED=True,
            ENV="development",
            EMAIL_SUPPRESS_IN_DEVELOPMENT=True,
            EMAIL_SERVICE_PROVIDER="ses",
            JWT_PRIVATE_KEY="dummy",
            JWT_PUBLIC_KEY="dummy",
        )

        service = create_email_service(settings)
        assert isinstance(service, MockEmailService)

    @pytest.mark.asyncio
    async def test_create_email_service_ses(self):
        """Test creating SES email service."""
        settings = Settings(
            EMAIL_ENABLED=True,
            ENV="development",
            EMAIL_SUPPRESS_IN_DEVELOPMENT=False,
            EMAIL_SERVICE_PROVIDER="ses",
            AWS_SES_REGION="us-east-1",
            AWS_SES_FROM_EMAIL="test@example.com",
            AWS_ACCESS_KEY_ID="test_key",
            AWS_SECRET_ACCESS_KEY="test_secret",
            JWT_PRIVATE_KEY="dummy",
            JWT_PUBLIC_KEY="dummy",
        )

        with patch("app.infrastructure.email.email_service.boto3.client"):
            service = create_email_service(settings)
            assert isinstance(service, SESEmailService)

    @pytest.mark.asyncio
    async def test_create_email_service_mock(self):
        """Test creating mock email service."""
        settings = Settings(
            EMAIL_ENABLED=True,
            EMAIL_SERVICE_PROVIDER="mock",
            JWT_PRIVATE_KEY="dummy",
            JWT_PUBLIC_KEY="dummy",
        )

        service = create_email_service(settings)
        assert isinstance(service, MockEmailService)

    @pytest.mark.asyncio
    async def test_create_email_service_unknown_provider(self):
        """Test creating email service with unknown provider."""
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            Settings(
                EMAIL_ENABLED=True,
                EMAIL_SERVICE_PROVIDER="unknown",
                JWT_PRIVATE_KEY="dummy",
                JWT_PUBLIC_KEY="dummy",
            )


class TestMockEmailService:
    """Test cases for mock email service."""

    @pytest.fixture
    def mock_service(self):
        """Create mock email service instance."""
        return MockEmailService()

    @pytest.mark.asyncio
    async def test_send_email(self, mock_service):
        """Test sending email with mock service."""
        message = EmailMessage(
            to_addresses=["test@example.com"],
            subject="Test Subject",
            html_body="<p>Test HTML</p>",
            text_body="Test text",
        )

        response = await mock_service.send_email(message)

        assert response.success is True
        assert response.message_id == "mock-1"
        assert response.status_code == 200
        assert len(mock_service.sent_emails) == 1

        email_data = mock_service.sent_emails[0]
        assert email_data["to"] == ["test@example.com"]
        assert email_data["subject"] == "Test Subject"

    @pytest.mark.asyncio
    async def test_send_template_email(self, mock_service):
        """Test sending template email with mock service."""
        template_data = {"user_name": "John", "reset_url": "https://example.com/reset"}

        response = await mock_service.send_template_email(
            EmailTemplate.PASSWORD_RESET, ["test@example.com"], template_data
        )

        assert response.success is True
        assert response.message_id == "mock-template-1"
        assert len(mock_service.sent_emails) == 1

        email_data = mock_service.sent_emails[0]
        assert email_data["template"] == "password_reset"
        assert email_data["to"] == ["test@example.com"]
        assert email_data["template_data"] == template_data

    @pytest.mark.asyncio
    async def test_send_password_reset_email(self, mock_service):
        """Test sending password reset email."""
        response = await mock_service.send_password_reset_email(
            "test@example.com", "https://example.com/reset"
        )

        assert response.success is True
        assert response.message_id == "mock-password-reset-1"
        assert len(mock_service.sent_emails) == 1

        email_data = mock_service.sent_emails[0]
        assert email_data["type"] == "password_reset"
        assert email_data["to"] == ["test@example.com"]
        assert email_data["reset_url"] == "https://example.com/reset"

    @pytest.mark.asyncio
    async def test_send_invitation_email(self, mock_service):
        """Test sending invitation email."""
        response = await mock_service.send_invitation_email(
            "test@example.com", "https://example.com/invite", "Test Organization"
        )

        assert response.success is True
        assert response.message_id == "mock-invitation-1"
        assert len(mock_service.sent_emails) == 1

        email_data = mock_service.sent_emails[0]
        assert email_data["type"] == "invitation"
        assert email_data["organization_name"] == "Test Organization"

    @pytest.mark.asyncio
    async def test_send_password_change_notification(self, mock_service):
        """Test sending password change notification."""
        response = await mock_service.send_password_change_notification(
            "test@example.com", "John Doe"
        )

        assert response.success is True
        assert response.message_id == "mock-password-change-1"
        assert len(mock_service.sent_emails) == 1

        email_data = mock_service.sent_emails[0]
        assert email_data["type"] == "password_change_notification"
        assert email_data["user_name"] == "John Doe"

    @pytest.mark.asyncio
    async def test_verify_email_identity(self, mock_service):
        """Test email identity verification."""
        response = await mock_service.verify_email_identity("test@example.com")

        assert response.success is True
        assert response.message_id == "mock-verification-token"
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_verify_domain_identity(self, mock_service):
        """Test domain identity verification."""
        response = await mock_service.verify_domain_identity("example.com")

        assert response.success is True
        assert response.message_id == "mock-domain-verification-token"
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_get_send_quota(self, mock_service):
        """Test getting send quota."""
        quota = await mock_service.get_send_quota()

        assert quota["max_24_hour_send"] == 1000
        assert quota["max_send_rate"] == 10
        assert quota["sent_last_24_hours"] == 42

    def test_clear_sent_emails(self, mock_service):
        """Test clearing sent emails."""
        # Add some emails
        mock_service.sent_emails.append({"test": "data"})
        assert len(mock_service.sent_emails) == 1

        # Clear emails
        mock_service.clear_sent_emails()
        assert len(mock_service.sent_emails) == 0

    def test_get_sent_emails(self, mock_service):
        """Test getting sent emails."""
        # Add some emails
        test_email = {"test": "data"}
        mock_service.sent_emails.append(test_email)

        emails = mock_service.get_sent_emails()
        assert len(emails) == 1
        assert emails[0] == test_email

        # Ensure returned list is a copy
        emails.clear()
        assert len(mock_service.sent_emails) == 1


class TestSESEmailService:
    """Test cases for SES email service."""

    @pytest.fixture
    def ses_service(self):
        """Create SES email service instance with mocked boto3."""
        with patch("app.infrastructure.email.email_service.boto3.client") as mock_boto3:
            mock_client = Mock()
            mock_boto3.return_value = mock_client

            service = SESEmailService(
                aws_region="us-east-1",
                from_email="test@example.com",
                from_name="Test Sender",
            )
            service.ses_client = mock_client
            return service

    @pytest.mark.asyncio
    async def test_send_email_success(self, ses_service):
        """Test successful email sending."""
        # Mock successful SES response
        mock_response = {"MessageId": "test-message-id"}
        ses_service.ses_client.send_email.return_value = mock_response

        message = EmailMessage(
            to_addresses=["test@example.com"],
            subject="Test Subject",
            html_body="<p>Test HTML</p>",
            text_body="Test text",
        )

        response = await ses_service.send_email(message)

        assert response.success is True
        assert response.message_id == "test-message-id"
        assert response.status_code == 200

        # Verify SES client was called correctly
        ses_service.ses_client.send_email.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_email_with_cc_bcc(self, ses_service):
        """Test sending email with CC and BCC."""
        mock_response = {"MessageId": "test-message-id"}
        ses_service.ses_client.send_email.return_value = mock_response

        message = EmailMessage(
            to_addresses=["test@example.com"],
            cc_addresses=["cc@example.com"],
            bcc_addresses=["bcc@example.com"],
            subject="Test Subject",
            html_body="<p>Test HTML</p>",
            text_body="Test text",
        )

        await ses_service.send_email(message)

        # Verify the call arguments include CC and BCC
        call_args = ses_service.ses_client.send_email.call_args[1]
        assert "CcAddresses" in call_args["Destination"]
        assert "BccAddresses" in call_args["Destination"]
        assert call_args["Destination"]["CcAddresses"] == ["cc@example.com"]
        assert call_args["Destination"]["BccAddresses"] == ["bcc@example.com"]

    @pytest.mark.asyncio
    async def test_send_email_client_error(self, ses_service):
        """Test handling SES client error."""
        from botocore.exceptions import ClientError

        error_response = {
            "Error": {
                "Code": "MessageRejected",
                "Message": "Email address is not verified",
            },
            "ResponseMetadata": {"HTTPStatusCode": 400},
        }
        ses_service.ses_client.send_email.side_effect = ClientError(
            error_response, "SendEmail"
        )

        message = EmailMessage(
            to_addresses=["test@example.com"],
            subject="Test Subject",
            html_body="<p>Test HTML</p>",
        )

        response = await ses_service.send_email(message)

        assert response.success is False
        assert "MessageRejected" in response.error_message
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_send_email_credentials_error(self, ses_service):
        """Test handling AWS credentials error."""
        from botocore.exceptions import NoCredentialsError

        ses_service.ses_client.send_email.side_effect = NoCredentialsError()

        message = EmailMessage(
            to_addresses=["test@example.com"],
            subject="Test Subject",
            html_body="<p>Test HTML</p>",
        )

        response = await ses_service.send_email(message)

        assert response.success is False
        assert "credentials" in response.error_message.lower()
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_send_template_email(self, ses_service):
        """Test sending template email."""
        mock_response = {"MessageId": "test-template-id"}
        ses_service.ses_client.send_email.return_value = mock_response

        # Use full template data required by the template method
        template_data = {
            "user_name": "John",
            "reset_url": "https://example.com/reset",
            "support_email": "support@example.com",
            "brand_name": "TestCorp",
        }

        response = await ses_service.send_template_email(
            EmailTemplate.PASSWORD_RESET, ["test@example.com"], template_data
        )

        assert response.success is True
        assert response.message_id == "test-template-id"
        ses_service.ses_client.send_email.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_password_reset_email(self, ses_service):
        """Test sending password reset email."""
        mock_response = {"MessageId": "test-reset-id"}
        ses_service.ses_client.send_email.return_value = mock_response

        response = await ses_service.send_password_reset_email(
            "test@example.com", "https://example.com/reset"
        )

        assert response.success is True
        assert response.message_id == "test-reset-id"
        ses_service.ses_client.send_email.assert_called_once()

    @pytest.mark.asyncio
    async def test_verify_email_identity(self, ses_service):
        """Test email identity verification."""
        mock_response = {"VerificationToken": "test-token"}
        ses_service.ses_client.verify_email_identity.return_value = mock_response

        response = await ses_service.verify_email_identity("test@example.com")

        assert response.success is True
        assert response.message_id == "test-token"
        ses_service.ses_client.verify_email_identity.assert_called_once_with(
            EmailAddress="test@example.com"
        )

    @pytest.mark.asyncio
    async def test_verify_domain_identity(self, ses_service):
        """Test domain identity verification."""
        mock_response = {"VerificationToken": "test-domain-token"}
        ses_service.ses_client.verify_domain_identity.return_value = mock_response

        response = await ses_service.verify_domain_identity("example.com")

        assert response.success is True
        assert response.message_id == "test-domain-token"
        ses_service.ses_client.verify_domain_identity.assert_called_once_with(
            Domain="example.com"
        )

    @pytest.mark.asyncio
    async def test_get_send_quota(self, ses_service):
        """Test getting send quota."""
        mock_response = {
            "Max24HourSend": 1000,
            "MaxSendRate": 10,
            "SentLast24Hours": 42,
        }
        ses_service.ses_client.get_send_quota.return_value = mock_response

        quota = await ses_service.get_send_quota()

        assert quota["max_24_hour_send"] == 1000
        assert quota["max_send_rate"] == 10
        assert quota["sent_last_24_hours"] == 42
        ses_service.ses_client.get_send_quota.assert_called_once()

    def test_get_from_address(self, ses_service):
        """Test getting formatted from address."""
        # Test with custom from address
        result = ses_service._get_from_address("custom@example.com")
        assert result == "custom@example.com"

        # Test with default from name
        result = ses_service._get_from_address()
        assert result == "Test Sender <test@example.com>"

        # Test with no from name
        ses_service.from_name = None
        result = ses_service._get_from_address()
        assert result == "test@example.com"

    def test_generate_template_content(self, ses_service):
        """Test template content generation."""
        # Test password reset template
        template_data = {
            "reset_url": "https://example.com/reset",
            "support_email": "support@example.com",
            "current_year": 2025,
        }

        html_body, text_body, subject = ses_service._generate_template_content(
            EmailTemplate.PASSWORD_RESET, template_data
        )

        assert "Reset Your Password" in subject
        assert "https://example.com/reset" in html_body
        assert "https://example.com/reset" in text_body
        assert "support@example.com" in html_body

    def test_generate_invitation_template_content(self, ses_service):
        """Test invitation template content generation."""
        template_data = {
            "invitation_url": "https://example.com/invite",
            "organization_name": "Test Org",
            "support_email": "support@example.com",
            "current_year": 2025,
        }

        html_body, text_body, subject = ses_service._generate_template_content(
            EmailTemplate.INVITATION, template_data
        )

        assert "Test Org" in subject
        assert "https://example.com/invite" in html_body
        assert "Test Org" in html_body
        # Check that support email is used (since we changed template to use it)
        assert "support@example.com" in html_body

    def test_generate_password_change_template_content(self, ses_service):
        """Test password change notification template content generation."""
        template_data = {
            "user_name": "John Doe",
            "support_email": "support@example.com",
            "current_year": 2025,
        }

        html_body, text_body, subject = ses_service._generate_template_content(
            EmailTemplate.PASSWORD_CHANGE_NOTIFICATION, template_data
        )

        assert "Your Password Has Been Changed" in subject
        assert "John Doe" in html_body
        assert "John Doe" in text_body
