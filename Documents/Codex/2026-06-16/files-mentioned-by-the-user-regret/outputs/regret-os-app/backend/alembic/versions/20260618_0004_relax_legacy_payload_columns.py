"""relax legacy payload columns

Revision ID: 20260618_0004
Revises: 20260618_0003
Create Date: 2026-06-18
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20260618_0004"
down_revision = "20260618_0003"
branch_labels = None
depends_on = None


def _has_column(table_name: str, column_name: str) -> bool:
    bind = op.get_bind()
    return column_name in {column["name"] for column in sa.inspect(bind).get_columns(table_name)}


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table("baselines") and _has_column("baselines", "payload"):
        op.alter_column("baselines", "payload", existing_type=sa.JSON(), nullable=True)
    if inspector.has_table("trajectories") and _has_column("trajectories", "payload"):
        op.alter_column("trajectories", "payload", existing_type=sa.JSON(), nullable=True)


def downgrade() -> None:
    pass
