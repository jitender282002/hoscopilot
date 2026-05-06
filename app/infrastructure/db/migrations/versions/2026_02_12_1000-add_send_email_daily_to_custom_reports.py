"""add send_email_daily to custom_reports

Revision ID: add_send_email_daily
Revises: 796fb8508ad9
Create Date: 2026-02-12 10:00:00+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "add_send_email_daily_cr"
down_revision: Union[str, Sequence[str], None] = "796fb8508ad9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "custom_reports",
        sa.Column("send_email_daily", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column("custom_reports", "send_email_daily")
