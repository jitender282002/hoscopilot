"""add_user_dashboard_preferences

Revision ID: abc123def456
Revises: dfbcc723c186
Create Date: 2026-01-12 12:45:00.000000+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'abc123def456'
down_revision: Union[str, Sequence[str], None] = 'dfbcc723c186'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'user_dashboard_preferences',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('user_type', sa.String(length=20), nullable=False),
        sa.Column('section_id', sa.String(length=100), nullable=False),
        sa.Column('position', sa.Integer(), nullable=False),
        sa.Column('is_visible', sa.Boolean(), nullable=False),
        sa.Column('width', sa.Integer(), nullable=True),
        sa.Column('height', sa.Integer(), nullable=True),
        sa.Column('configuration', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_user_dashboard_preferences')),
        sa.UniqueConstraint('user_id', 'user_type', 'section_id', name='uq_user_dashboard_section')
    )
    op.create_index(op.f('ix_user_dashboard_preferences_user_id'), 'user_dashboard_preferences', ['user_id'], unique=False)
    op.create_index(op.f('ix_user_dashboard_preferences_user_type'), 'user_dashboard_preferences', ['user_type'], unique=False)
    op.create_index(op.f('ix_user_dashboard_preferences_section_id'), 'user_dashboard_preferences', ['section_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_user_dashboard_preferences_section_id'), table_name='user_dashboard_preferences')
    op.drop_index(op.f('ix_user_dashboard_preferences_user_type'), table_name='user_dashboard_preferences')
    op.drop_index(op.f('ix_user_dashboard_preferences_user_id'), table_name='user_dashboard_preferences')
    op.drop_table('user_dashboard_preferences')
