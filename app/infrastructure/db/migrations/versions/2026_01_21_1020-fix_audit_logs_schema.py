"""Fix audit_logs schema to match model

Revision ID: fix_audit_logs_schema
Revises: 1d55fd854e9f
Create Date: 2026-01-21 10:20:00.000000+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'fix_audit_logs_schema'
down_revision: Union[str, Sequence[str], None] = ('a30fe4d07b02', '1d55fd854e9f')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema - update audit_logs to match the model."""
    
    # Drop old indexes that reference old columns
    op.drop_index('idx_audit_logs_entity', table_name='audit_logs')
    op.drop_index('idx_audit_logs_user_id', table_name='audit_logs')
    op.drop_index('ix_audit_logs_user_id', table_name='audit_logs')
    
    # Rename columns to match model
    op.alter_column('audit_logs', 'entity_type', new_column_name='target_type',
                    existing_type=sa.String(50), existing_nullable=False, nullable=True)
    op.alter_column('audit_logs', 'entity_id', new_column_name='target_id',
                    existing_type=sa.String(36), existing_nullable=False, nullable=True)
    op.alter_column('audit_logs', 'changes', new_column_name='new_data',
                    existing_type=sa.JSON(), existing_nullable=False, nullable=True)
    
    # Add new columns
    op.add_column('audit_logs', sa.Column('actor_org_user_id', sa.BigInteger(), nullable=True))
    op.add_column('audit_logs', sa.Column('organization_id', sa.BigInteger(), nullable=True))
    op.add_column('audit_logs', sa.Column('severity', sa.String(20), nullable=True))
    op.add_column('audit_logs', sa.Column('user_agent', sa.Text(), nullable=True))
    op.add_column('audit_logs', sa.Column('request_id', sa.String(50), nullable=True))
    op.add_column('audit_logs', sa.Column('old_data', sa.JSON(), nullable=True))
    
    # Make action nullable=False is already correct
    # Make user_id nullable (it's being replaced by actor_admin_id/actor_org_user_id)
    op.alter_column('audit_logs', 'user_id', existing_type=sa.String(36), nullable=True)
    
    # Drop the description column as it's not in the model
    op.drop_column('audit_logs', 'description')
    
    # Add foreign key constraints for new columns
    op.create_foreign_key(
        'fk_audit_logs_actor_org_user_id_org_users',
        'audit_logs', 'org_users',
        ['actor_org_user_id'], ['id'],
        ondelete='SET NULL'
    )
    op.create_foreign_key(
        'fk_audit_logs_organization_id_organizations',
        'audit_logs', 'organizations',
        ['organization_id'], ['id'],
        ondelete='SET NULL'
    )
    
    # Create new indexes matching the model
    op.create_index('idx_audit_logs_actor_org_user', 'audit_logs', ['actor_org_user_id'], unique=False)
    op.create_index('idx_audit_logs_target', 'audit_logs', ['target_type', 'target_id'], unique=False)
    op.create_index('idx_audit_logs_organization', 'audit_logs', ['organization_id'], unique=False)
    op.create_index('idx_audit_logs_request_id', 'audit_logs', ['request_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema - revert audit_logs to original."""
    
    # Drop new indexes
    op.drop_index('idx_audit_logs_request_id', table_name='audit_logs')
    op.drop_index('idx_audit_logs_organization', table_name='audit_logs')
    op.drop_index('idx_audit_logs_target', table_name='audit_logs')
    op.drop_index('idx_audit_logs_actor_org_user', table_name='audit_logs')
    
    # Drop foreign key constraints
    op.drop_constraint('fk_audit_logs_organization_id_organizations', 'audit_logs', type_='foreignkey')
    op.drop_constraint('fk_audit_logs_actor_org_user_id_org_users', 'audit_logs', type_='foreignkey')
    
    # Add back description column
    op.add_column('audit_logs', sa.Column('description', sa.Text(), nullable=True))
    
    # Make user_id not nullable again
    op.alter_column('audit_logs', 'user_id', existing_type=sa.String(36), nullable=False)
    
    # Drop new columns
    op.drop_column('audit_logs', 'old_data')
    op.drop_column('audit_logs', 'request_id')
    op.drop_column('audit_logs', 'user_agent')
    op.drop_column('audit_logs', 'severity')
    op.drop_column('audit_logs', 'organization_id')
    op.drop_column('audit_logs', 'actor_org_user_id')
    
    # Rename columns back
    op.alter_column('audit_logs', 'new_data', new_column_name='changes',
                    existing_type=sa.JSON(), existing_nullable=True, nullable=False)
    op.alter_column('audit_logs', 'target_id', new_column_name='entity_id',
                    existing_type=sa.String(50), existing_nullable=True, nullable=False)
    op.alter_column('audit_logs', 'target_type', new_column_name='entity_type',
                    existing_type=sa.String(50), existing_nullable=True, nullable=False)
    
    # Recreate old indexes
    op.create_index('ix_audit_logs_user_id', 'audit_logs', ['user_id'], unique=False)
    op.create_index('idx_audit_logs_user_id', 'audit_logs', ['user_id'], unique=False)
    op.create_index('idx_audit_logs_entity', 'audit_logs', ['entity_type', 'entity_id'], unique=False)
