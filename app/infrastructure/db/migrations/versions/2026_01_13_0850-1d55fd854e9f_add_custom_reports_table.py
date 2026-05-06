"""add_custom_reports_table

Revision ID: 1d55fd854e9f
Revises: a30fe4d07b02
Create Date: 2026-01-13 08:50:56.877539+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1d55fd854e9f'
down_revision: Union[str, Sequence[str], None] = 'a30fe4d07b02'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create custom_reports table."""
    op.create_table(
        'custom_reports',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('report_name', sa.String(length=255), nullable=False),
        sa.Column('organization_id', sa.BigInteger(), nullable=True),
        sa.Column('created_by', sa.BigInteger(), nullable=True),
        sa.Column('output_filters', sa.JSON(), nullable=False),
        sa.Column('x_axis', sa.String(length=100), nullable=False),
        sa.Column('y_axis', sa.String(length=100), nullable=False),
        sa.Column('configuration', sa.JSON(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_custom_reports')),
    )
    op.create_index(op.f('ix_custom_reports_report_name'), 'custom_reports', ['report_name'], unique=False)
    op.create_index(op.f('ix_custom_reports_organization_id'), 'custom_reports', ['organization_id'], unique=False)
    op.create_index(op.f('ix_custom_reports_created_by'), 'custom_reports', ['created_by'], unique=False)


def downgrade() -> None:
    """Drop custom_reports table."""
    op.drop_index(op.f('ix_custom_reports_created_by'), table_name='custom_reports')
    op.drop_index(op.f('ix_custom_reports_organization_id'), table_name='custom_reports')
    op.drop_index(op.f('ix_custom_reports_report_name'), table_name='custom_reports')
    op.drop_table('custom_reports')
