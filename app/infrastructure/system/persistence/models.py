from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.system.models.contact import ContactSubmission
from app.infrastructure.db.models.base import Base


class ContactSubmissionModel(Base):
    __tablename__ = "contact_submissions"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    company: Mapped[str] = mapped_column(String(200), nullable=False)
    contact_number: Mapped[str] = mapped_column(String(20), nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    # Metadata
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(255), nullable=True)

    def to_domain(self) -> ContactSubmission:
        return ContactSubmission(
            id=self.id,
            name=self.name,
            email=self.email,
            company=self.company,
            contact_number=self.contact_number,
            notes=self.notes,
            resolved=self.resolved,
            created_at=self.created_at,
            ip_address=self.ip_address,
            user_agent=self.user_agent,
        )

    @classmethod
    def from_domain(cls, entity: ContactSubmission) -> "ContactSubmissionModel":
        return cls(
            id=entity.id,
            name=entity.name,
            email=entity.email,
            company=entity.company,
            contact_number=entity.contact_number,
            notes=entity.notes,
            resolved=entity.resolved,
            created_at=entity.created_at,
            ip_address=entity.ip_address,
            user_agent=entity.user_agent,
        )
