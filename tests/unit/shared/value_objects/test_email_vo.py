from unittest.mock import patch

import pytest

from app.domain.shared.value_objects.email import Email, EmailValidationError


class TestEmailValueObject:
    def test_valid_email_creation(self):
        """Test creating a valid email with default settings (allow all)."""
        with patch("app.domain.shared.value_objects.email.get_settings") as mock_settings:
            mock_settings.return_value.ALLOWED_EMAIL_DOMAINS = []

            email_str = "user@example.com"
            email = Email.create(email_str)
            assert email.value == email_str
            assert email.domain == "example.com"
            assert str(email) == email_str

    def test_invalid_email_format(self):
        """Test creating an email with invalid format."""
        invalid_emails = ["user", "user@", "@example.com", "user@.com"]
        for email_str in invalid_emails:
            with pytest.raises(EmailValidationError, match="Invalid email address"):
                # We use create here, but validation is in __post_init__ so direct init checks too
                # However, create sets up _allowed_domains, so strict usage prefers create
                Email.create(email_str)

    def test_allowed_domains_happy_path(self):
        """Test email creation with configured allowed domains."""
        with patch("app.domain.shared.value_objects.email.get_settings") as mock_settings:
            mock_settings.return_value.ALLOWED_EMAIL_DOMAINS = ["acuron.ai", "example.com"]

            # Should succeed
            email = Email.create("user@acuron.ai")
            assert email.value == "user@acuron.ai"

            email = Email.create("user@example.com")
            assert email.value == "user@example.com"

    def test_disallowed_domain(self):
        """Test email creation with disallowed domain."""
        with patch("app.domain.shared.value_objects.email.get_settings") as mock_settings:
            mock_settings.return_value.ALLOWED_EMAIL_DOMAINS = ["acuron.ai"]

            # Should fail
            with pytest.raises(EmailValidationError, match="is not allowed"):
                Email.create("user@gmail.com")

    def test_custom_allowed_domains_param(self):
        """Test passing allowed_domains explicitly to create()."""
        # settings might have nothing or something conflicting, but param overrides
        with patch("app.domain.shared.value_objects.email.get_settings") as mock_settings:
            mock_settings.return_value.ALLOWED_EMAIL_DOMAINS = ["acuron.ai"]

            # Pass custom domains
            email = Email.create("user@custom.com", allowed_domains=["custom.com"])
            assert email.value == "user@custom.com"

            # Should fail if not in custom list (even if valid otherwise? logic says explicitly passed list is used)
            with pytest.raises(EmailValidationError):
                Email.create("user@acuron.ai", allowed_domains=["custom.com"])

    def test_case_insensitivity(self):
        """Test that domain matching is case-insensitive."""
        with patch("app.domain.shared.value_objects.email.get_settings") as mock_settings:
            # Set mixed case in settings
            mock_settings.return_value.ALLOWED_EMAIL_DOMAINS = ["Acuron.AI"]

            # Email with different case
            email = Email.create("user@acuron.ai")
            assert email.value == "user@acuron.ai"
            assert email.domain == "acuron.ai"

            # Create with upper case email
            email2 = Email.create("user@ACURON.AI")
            assert email2.value == "user@ACURON.AI"
            assert email2.domain == "acuron.ai"

    def test_with_allowed_domains(self):
        """Test with_allowed_domains method."""
        email = Email.create("user@example.com", allowed_domains=["example.com"])

        # Create new with different (incompatible) domain
        with pytest.raises(EmailValidationError):
            email.with_allowed_domains(["other.com"])

        # Create new with compatible
        new_email = email.with_allowed_domains(["example.com", "other.com"])
        assert new_email.value == email.value
        assert "other.com" in new_email._allowed_domains

    def test_direct_init_default_allowed_domains(self):
        """Test direct initialization uses empty allowed domains by default."""
        email = Email("user@example.com")
        assert len(email._allowed_domains) == 0
        # No validation error because empty allowed_domains allows all

    def test_immutability(self):
        """Test that Email object is immutable."""
        email = Email.create("user@example.com")
        with pytest.raises(Exception):
            email.value = "new@example.com"
