"""add_password_changed_at_to_org_users

Revision ID: dfbcc723c186
Revises: 2242913ed826
Create Date: 2026-01-02 16:53:00.000000+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'dfbcc723c186'
down_revision: Union[str, Sequence[str], None] = '2242913ed826'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('org_users', sa.Column('password_changed_at', sa.DateTime(timezone=True), nullable=True))
    op.create_index(op.f('ix_org_users_password_changed_at'), 'org_users', ['password_changed_at'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_org_users_password_changed_at'), table_name='org_users')
    op.drop_column('org_users', 'password_changed_at')
