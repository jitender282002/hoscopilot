"""add_profile_photo_url_to_org_users

Revision ID: 2242913ed826
Revises: 4f46463e56b7
Create Date: 2025-12-18 13:49:28.506998+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2242913ed826'
down_revision: Union[str, Sequence[str], None] = '4f46463e56b7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('org_users', sa.Column('profile_photo_url', sa.String(length=512), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('org_users', 'profile_photo_url')
