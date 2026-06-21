"""normalize trajectory timestamps

Revision ID: 20260618_0006
Revises: 20260618_0005
Create Date: 2026-06-18
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20260618_0006"
down_revision = "20260618_0005"
branch_labels = None
depends_on = None


def _column_type_name(table_name: str, column_name: str) -> str:
    bind = op.get_bind()
    for column in sa.inspect(bind).get_columns(table_name):
        if column["name"] == column_name:
            return str(column["type"]).lower()
    return ""


def upgrade() -> None:
    bind = op.get_bind()
    if not sa.inspect(bind).has_table("trajectories"):
        return
    if bind.dialect.name == "postgresql" and (
        "char" in _column_type_name("trajectories", "created_at")
        or "text" in _column_type_name("trajectories", "created_at")
    ):
        op.execute("ALTER TABLE trajectories ALTER COLUMN created_at TYPE timestamp with time zone USING now()")


def downgrade() -> None:
    pass
