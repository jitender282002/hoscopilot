from __future__ import annotations

import logging
from typing import Dict, Type

from app.core.config import Settings
from app.domain.admin_users.services.email_service import EmailService
from app.infrastructure.email.email_service import SESEmailService
from app.infrastructure.email.mock_email_service import MockEmailService

logger = logging.getLogger(__name__)


class EmailServiceRegistry:
    """Registry for email service providers following Open/Closed Principle."""

    _providers: Dict[str, Type[EmailService]] = {
        "mock": MockEmailService,
        "ses": SESEmailService,
    }

    @classmethod
    def register(cls, name: str, provider_class: Type[EmailService]) -> None:
        """Register a new email service provider.

        Args:
            name: Provider name
            provider_class: Provider class
        """
        cls._providers[name.lower()] = provider_class

    @classmethod
    def get_provider(cls, name: str) -> Type[EmailService]:
        """Get email service provider by name.

        Args:
            name: Provider name

        Returns:
            Provider class

        Raises:
            ValueError: If provider not found
        """
        provider = cls._providers.get(name.lower())
        if not provider:
            available = ", ".join(cls._providers.keys())
            raise ValueError(f"Unknown email provider: {name}. Available: {available}")
        return provider


def create_email_service(settings: Settings) -> EmailService:
    """Factory function to create email service based on configuration."""

    # Check if email is enabled
    if not settings.EMAIL_ENABLED:
        logger.info("Email service disabled in configuration")
        return MockEmailService()

    # In development, suppress emails if configured
    if settings.ENV == "development" and settings.EMAIL_SUPPRESS_IN_DEVELOPMENT:
        logger.info("Email service suppressed in development mode")
        return MockEmailService()

    # Get provider from registry
    provider_name = settings.EMAIL_SERVICE_PROVIDER.lower()
    provider_class = EmailServiceRegistry.get_provider(provider_name)

    logger.info(f"Creating email service with provider: {provider_name}")

    if provider_name == "ses":
        return provider_class(
            aws_region=settings.AWS_SES_REGION,
            from_email=settings.AWS_SES_FROM_EMAIL,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY.get_secret_value()
            if settings.AWS_SECRET_ACCESS_KEY
            else None,
            support_email=settings.EMAIL_SUPPORT_EMAIL,
            website_url=settings.EMAIL_WEBSITE_URL,
            brand_name=settings.EMAIL_BRAND_NAME,
        )

    return provider_class()
