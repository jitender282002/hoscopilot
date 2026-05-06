from __future__ import annotations

from app.domain.org_users.entities import Invitation
from app.domain.shared.value_objects.email import Email
from app.domain.enums.organization import OrgUserRoleEnum
from app.infrastructure.db.models.org_users.invitation import Invitation as InvitationModel


class InvitationMapper:
    # ---------------------- Model -> Domain -----------------------
    @staticmethod
    def to_domain(model: InvitationModel) -> Invitation:
        return Invitation(
            id=model.id,
            email=Email(model.email),
            organization_id=model.organization_id,
            invited_by_id=model.invited_by,
            role=OrgUserRoleEnum(model.role),
            permissions=model.permissions or [],
            status=model.status,
            token=model.token,
            expires_at=model.expires_at,
            accepted_at=model.accepted_at,
            is_accepted=model.status == "accepted",
            created_at=model.created_at,
            updated_at=model.created_at,  # Invitation doesn't have updated_at in model, using created_at or None
        )

    # ---------------------- Domain -> Model -----------------------
    @staticmethod
    def to_model(entity: Invitation) -> InvitationModel:
        return InvitationModel(
            id=entity.id,
            organization_id=entity.organization_id,
            email=entity.email.value,
            role=entity.role.value,
            permissions=entity.permissions,
            status=entity.status,
            token=entity.token,
            created_at=entity.created_at,
            expires_at=entity.expires_at,
            accepted_at=entity.accepted_at,
            invited_by=entity.invited_by_id,
        )
