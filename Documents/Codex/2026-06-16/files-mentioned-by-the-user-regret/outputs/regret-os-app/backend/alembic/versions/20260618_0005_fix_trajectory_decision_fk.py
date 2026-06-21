"""fix trajectory decision foreign key

Revision ID: 20260618_0005
Revises: 20260618_0004
Create Date: 2026-06-18
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20260618_0005"
down_revision = "20260618_0004"
branch_labels = None
depends_on = None


def _fk_names(table_name: str) -> set[str]:
    bind = op.get_bind()
    return {fk["name"] for fk in sa.inspect(bind).get_foreign_keys(table_name)}


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("trajectories"):
        return

    names = _fk_names("trajectories")
    if "trajectories_decision_id_fkey" in names:
        op.drop_constraint("trajectories_decision_id_fkey", "trajectories", type_="foreignkey")
    if bind.dialect.name == "postgresql" and inspector.has_table("decision_records"):
        op.execute(
            """
            DELETE FROM trajectories
            WHERE decision_id IS NOT NULL
              AND decision_id NOT IN (SELECT id FROM decision_records)
            """
        )
    if "fk_trajectories_decision_records" not in _fk_names("trajectories"):
        op.create_foreign_key(
            "fk_trajectories_decision_records",
            "trajectories",
            "decision_records",
            ["decision_id"],
            ["id"],
            ondelete="CASCADE",
        )


def downgrade() -> None:
    pass
