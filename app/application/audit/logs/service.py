from sqlalchemy.ext.asyncio import AsyncSession

from app.application.audit.logs.mappers import AuditLogMapper


class AuditLogService:
    async def log_events(self, session: AsyncSession, events: list):
        for evt in events:
            session.add(AuditLogMapper.from_event(evt))
        await session.flush()  # non-committing, safe for unit of work
