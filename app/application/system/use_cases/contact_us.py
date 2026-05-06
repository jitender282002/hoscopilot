"""Use case for handling contact us form submissions."""

from __future__ import annotations

from typing import Any

import opentelemetry.trace as trace

from app.application.system.dto.request import ContactUsDTO
from app.application.system.dto.response import ContactUsResponseDTO
from app.domain.admin_users.services.email_service import EmailService
from app.domain.system.models.contact import ContactSubmission
from app.domain.system.repositories.contact_repository import ContactRepository
from app.infrastructure.db.unit_of_work import UnitOfWork

tracer = trace.get_tracer(__name__)

# Contact email address
CONTACT_EMAIL = "neelabhp@Acuron.ai"
# CONTACT_EMAIL = "hello@acuron.ai"


class ContactUsUseCase:
    """Use case for handling contact us form submissions."""

    def __init__(
        self,
        email_service: EmailService,
        contact_repository: ContactRepository,
        unit_of_work: UnitOfWork,
        logger: Any,
    ) -> None:
        self._email_service = email_service
        self._contact_repository = contact_repository
        self._unit_of_work = unit_of_work
        self._logger = logger

    async def execute(self, dto: ContactUsDTO) -> ContactUsResponseDTO:
        """
        Process contact us form submission and send email.

        Args:
            dto: ContactUsDTO containing contact information

        Returns:
            ContactUsResponseDTO with success status and message
        """
        with tracer.start_as_current_span("system.contact_us") as span:
            span.set_attribute("contact_email", dto.email)
            span.set_attribute("contact_name", dto.name)
            span.set_attribute("company", dto.company)

            # Save submission to database within session context
            async with self._unit_of_work:
                submission = ContactSubmission.create(
                    name=dto.name,
                    email=dto.email,
                    company=dto.company,
                    contact_number=dto.contact_number,
                    notes=dto.notes,
                )
                await self._contact_repository.save(submission)
                await self._unit_of_work.commit()

            # Send email to hello@acuron.ai using template-based method
            # Don't check email_response.success - always return success like forgot password
            # This prevents revealing email service errors to users
            email_response = await self._email_service.send_contact_us_email(
                to_email=CONTACT_EMAIL,
                contact_name=dto.name,
                contact_email=dto.email,
                company=dto.company,
                contact_number=dto.contact_number,
                notes=dto.notes,
            )

            # Send confirmation email to the sender
            confirmation_response = await self._email_service.send_contact_us_confirmation(
                to_email=dto.email,
                contact_name=dto.name,
            )

            # Log email results (but don't expose errors to user)
            if email_response.success:
                self._logger.info(
                    "Contact us email sent successfully from {email}",
                    email=dto.email,
                    extra={
                        "contact_name": dto.name,
                        "company": dto.company,
                        "message_id": email_response.message_id,
                    },
                )
            else:
                # Log error internally but don't expose to user
                error_msg = email_response.error_message or "Failed to send email"
                self._logger.error(
                    "Failed to send contact us email from {email}: {error}",
                    email=dto.email,
                    error=error_msg,
                    extra={
                        "contact_name": dto.name,
                        "company": dto.company,
                    },
                )
            
            # Log confirmation email result
            if confirmation_response.success:
                self._logger.info(
                    "Contact us confirmation email sent successfully to {email}",
                    email=dto.email,
                    extra={
                        "contact_name": dto.name,
                        "message_id": confirmation_response.message_id,
                    },
                )
            else:
                # Log error internally but don't expose to user
                error_msg = confirmation_response.error_message or "Failed to send confirmation email"
                self._logger.error(
                    "Failed to send contact us confirmation email to {email}: {error}",
                    email=dto.email,
                    error=error_msg,
                    extra={
                        "contact_name": dto.name,
                    },
                )
            
            # Set span status based on main email (confirmation is secondary)
            if email_response.success:
                span.set_status(trace.Status(trace.StatusCode.OK))
            else:
                span.set_status(trace.Status(trace.StatusCode.ERROR, email_response.error_message or "Failed to send email"))

            # Always return success (same pattern as forgot password)
            return ContactUsResponseDTO(
                success=True,
                message="Thank you for contacting us. We'll get back to you soon.",
                message_id=email_response.message_id if email_response.success else None,
            )

