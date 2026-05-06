from __future__ import annotations

from app.domain.audit.logs.entities import AuditLog
from app.infrastructure.db.models.audit.log import AuditLogModel


class AuditLogMapper:
    """Mapper between AuditLog domain entity and AuditLogModel database model."""

    @staticmethod
    def to_model(entity: AuditLog) -> AuditLogModel:
        """Convert domain entity to database model."""
        return AuditLogModel(
            id=entity.id,
            actor_admin_id=entity.actor_admin_id,
            actor_org_user_id=entity.actor_org_user_id,
            organization_id=entity.organization_id,
            target_type=entity.target_type,
            target_id=entity.target_id,
            action=entity.action,
            severity=entity.severity,
            old_data=entity.old_data,
            new_data=entity.new_data,
            ip_address=entity.ip_address,
            user_agent=entity.user_agent,
            request_id=entity.request_id,
            occurred_at=entity.occurred_at,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
            deleted_at=entity.deleted_at,
        )

    @staticmethod
    def to_domain(model: AuditLogModel) -> AuditLog:
        """Convert database model to domain entity."""
        return AuditLog(
            id=model.id,
            actor_admin_id=model.actor_admin_id,
            actor_org_user_id=model.actor_org_user_id,
            organization_id=model.organization_id,
            target_type=str(model.target_type.value) if hasattr(model.target_type, 'value') else str(model.target_type),
            target_id=model.target_id,
            action=str(model.action.value) if hasattr(model.action, 'value') else str(model.action),
            severity=str(model.severity.value) if hasattr(model.severity, 'value') else str(model.severity),
            old_data=model.old_data,
            new_data=model.new_data,
            ip_address=model.ip_address,
            user_agent=model.user_agent,
            request_id=model.request_id,
            occurred_at=model.occurred_at,
            created_at=model.created_at,
            updated_at=model.updated_at,
            deleted_at=model.deleted_at,
        )
