from typing import List, Optional
from uuid import UUID

from sqlalchemy import func, select

from app.domain.system.models.contact import ContactSubmission
from app.domain.system.repositories.contact_repository import ContactRepository
from app.infrastructure.db.repositories.base import BaseRepository
from app.infrastructure.system.persistence.models import ContactSubmissionModel


class SQLAlchemyContactRepository(BaseRepository, ContactRepository):
    """SQLAlchemy implementation of ContactRepository."""

    async def save(self, submission: ContactSubmission) -> ContactSubmission:
        model = ContactSubmissionModel.from_domain(submission)
        self.session.add(model)
        await self.session.flush()
        return model.to_domain()

    async def get_by_id(self, submission_id: UUID) -> Optional[ContactSubmission]:
        result = await self.session.execute(
            select(ContactSubmissionModel).where(ContactSubmissionModel.id == submission_id)
        )
        model = result.scalar_one_or_none()
        return model.to_domain() if model else None

    async def list_submissions(
        self, 
        page: int = 1, 
        limit: int = 50,
        resolved: Optional[bool] = None
    ) -> List[ContactSubmission]:
        query = select(ContactSubmissionModel)
        
        if resolved is not None:
            query = query.where(ContactSubmissionModel.resolved == resolved)
            
        # Order by created_at desc
        query = query.order_by(ContactSubmissionModel.created_at.desc())
        
        # Pagination
        query = query.offset((page - 1) * limit).limit(limit)
        
        result = await self.session.execute(query)
        return [model.to_domain() for model in result.scalars().all()]

    async def count(self, resolved: Optional[bool] = None) -> int:
        query = select(func.count(ContactSubmissionModel.id))
        
        if resolved is not None:
            query = query.where(ContactSubmissionModel.resolved == resolved)
            
        result = await self.session.execute(query)
        return result.scalar_one() or 0
