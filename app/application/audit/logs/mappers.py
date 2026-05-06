from app.domain.audit.logs.entities import AuditLog
from app.domain.shared.events import DomainAuditEvent
from app.infrastructure.db.models.audit.log import AuditLogModel


class AuditLogMapper:
    @staticmethod
    def from_event(evt: DomainAuditEvent) -> AuditLogModel:
        return AuditLogModel(
            actor_admin_id=evt.actor_admin_id,
            actor_org_user_id=evt.actor_org_user_id,
            organization_id=evt.organization_id,
            target_type=evt.target_type,
            target_id=str(evt.target_id),
            action=evt.action,
            severity=evt.severity,
            old_data=evt.old_data,
            new_data=evt.new_data,
            ip_address=evt.ip_address,
            user_agent=evt.user_agent,
            request_id=evt.request_id,
        )

    @staticmethod
    def to_entity(m: AuditLogModel) -> AuditLog:
        return AuditLog(
            id=str(m.id),
            action=m.action,
            target_type=m.target_type,
            target_id=m.target_id,
            actor_admin_id=m.actor_admin_id,
            actor_org_user_id=m.actor_org_user_id,
            organization_id=m.organization_id,
            severity=m.severity,
            old_data=m.old_data,
            new_data=m.new_data,
            ip_address=m.ip_address,
            user_agent=m.user_agent,
            request_id=m.request_id,
            created_at=m.created_at,
        )
