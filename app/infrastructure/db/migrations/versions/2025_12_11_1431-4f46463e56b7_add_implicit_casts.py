"""add_implicit_casts

Revision ID: 4f46463e56b7
Revises: 8034c6ced445
Create Date: 2025-12-11 14:31:08.851158+00:00

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "4f46463e56b7"
down_revision: Union[str, Sequence[str], None] = "8034c6ced445"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    enums = [
        "admin_role_enum",
        "audit_action_enum",
        "audit_severity_enum",
        "audit_target_type_enum",
        "ehr_sync_status_enum",
        "ehr_integration_status_enum",
        "notification_type_enum",
        "notification_event_type_enum",
        "notification_severity_enum",
        "notification_target_type_enum",
        "notification_status_enum",
        "organization_status_enum",
        "org_user_status_enum",
        "org_user_role_enum",
        "org_user_permission_enum",
        "delete_permission_enum",
    ]

    for enum_name in enums:
        # Check if type exists before creating cast
        op.execute(
            f"""
            DO $$
            BEGIN
                IF EXISTS (SELECT 1 FROM pg_type WHERE typname = '{enum_name}') THEN
                    IF NOT EXISTS (
                        SELECT 1 FROM pg_cast c
                        JOIN pg_type s ON c.castsource = s.oid
                        JOIN pg_type t ON c.casttarget = t.oid
                        WHERE s.typname = 'varchar' AND t.typname = '{enum_name}'
                    ) THEN
                        CREATE CAST (character varying AS {enum_name}) WITH INOUT AS IMPLICIT;
                    END IF;
                END IF;
            END $$;
        """
        )


def downgrade() -> None:
    """Downgrade schema."""
    enums = [
        "admin_role_enum",
        "audit_action_enum",
        "audit_severity_enum",
        "audit_target_type_enum",
        "ehr_sync_status_enum",
        "ehr_integration_status_enum",
        "notification_type_enum",
        "notification_event_type_enum",
        "notification_severity_enum",
        "notification_target_type_enum",
        "notification_status_enum",
        "organization_status_enum",
        "org_user_status_enum",
        "org_user_role_enum",
        "org_user_permission_enum",
        "delete_permission_enum",
    ]

    for enum_name in enums:
        op.execute(
            f"""
            DO $$
            BEGIN
                IF EXISTS (SELECT 1 FROM pg_type WHERE typname = '{enum_name}') THEN
                    DROP CAST IF EXISTS (character varying AS {enum_name});
                END IF;
            END $$;
        """
        )
