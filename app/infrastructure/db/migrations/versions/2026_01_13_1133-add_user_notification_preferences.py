"""add_user_notification_preferences

Revision ID: 7a8b9c0d1e2f
Revises: abc123def456
Create Date: 2026-01-13 11:33:00.000000+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7a8b9c0d1e2f'
down_revision: Union[str, Sequence[str], None] = 'abc123def456'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'user_notification_preferences',
        sa.Column('id', sa.BigInteger(), nullable=False),
        sa.Column('user_id', sa.BigInteger(), nullable=False),
        sa.Column('user_type', sa.String(length=20), nullable=False),
        sa.Column('send_to_dashboard', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('send_to_email', sa.Boolean(), nullable=True),
        sa.Column('denial_trend_enabled', sa.Boolean(), nullable=True),
        sa.Column('cash_flow_enabled', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_user_notification_preferences')),
        sa.UniqueConstraint('user_id', 'user_type', name='uq_user_notification_preferences'),
    )
    op.create_index(op.f('ix_user_notification_preferences_user_id'), 'user_notification_preferences', ['user_id'], unique=False)
    op.create_index(op.f('ix_user_notification_preferences_user_type'), 'user_notification_preferences', ['user_type'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_user_notification_preferences_user_type'), table_name='user_notification_preferences')
    op.drop_index(op.f('ix_user_notification_preferences_user_id'), table_name='user_notification_preferences')
    op.drop_table('user_notification_preferences')
