from sqlalchemy.ext.asyncio import AsyncSession

from app.application.audit.logs.service import AuditLogService


class AuditLogger:
    def __init__(self):
        self.service = AuditLogService()

    async def persist(self, session: AsyncSession, domain_events: list):
        await self.service.log_events(session, domain_events)
