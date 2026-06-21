"""governance inngest baseline rollups

Revision ID: 20260618_0007
Revises: 20260618_0006
Create Date: 2026-06-18
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20260618_0007"
down_revision = "20260618_0006"
branch_labels = None
depends_on = None


def _columns(table_name: str) -> set[str]:
    bind = op.get_bind()
    return {column["name"] for column in sa.inspect(bind).get_columns(table_name)}


def _add_column_if_missing(table_name: str, column: sa.Column) -> None:
    if column.name not in _columns(table_name):
        op.add_column(table_name, column)


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if inspector.has_table("baselines"):
        _add_column_if_missing("baselines", sa.Column("workload_pattern_label", sa.String(length=80), nullable=True))
        _add_column_if_missing("baselines", sa.Column("burnout_history_flag", sa.Boolean(), nullable=True))
        _add_column_if_missing("baselines", sa.Column("rolling_window_days", sa.Integer(), nullable=True))
        _add_column_if_missing("baselines", sa.Column("last_rollup_at", sa.DateTime(timezone=True), nullable=True))
        if bind.dialect.name == "postgresql":
            op.execute("UPDATE baselines SET workload_pattern_label = 'calibrating' WHERE workload_pattern_label IS NULL")
            op.execute("UPDATE baselines SET burnout_history_flag = false WHERE burnout_history_flag IS NULL")
            op.execute("UPDATE baselines SET rolling_window_days = 14 WHERE rolling_window_days IS NULL")

    if not inspector.has_table("governance_runs"):
        op.create_table(
            "governance_runs",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
            sa.Column("action_type", sa.String(length=80), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False),
            sa.Column("budget_limit", sa.Integer(), nullable=False),
            sa.Column("estimated_cost", sa.Integer(), nullable=False),
            sa.Column("approval_required", sa.Boolean(), nullable=False),
            sa.Column("approval_granted", sa.Boolean(), nullable=False),
            sa.Column("reason", sa.Text(), nullable=False),
            sa.Column("metadata_payload", sa.JSON(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_governance_runs_user_id", "governance_runs", ["user_id"])

    if not inspector.has_table("inngest_events"):
        op.create_table(
            "inngest_events",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("event_id", sa.String(length=120), nullable=False, unique=True),
            sa.Column("name", sa.String(length=120), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False),
            sa.Column("attempts", sa.Integer(), nullable=False),
            sa.Column("step_results", sa.JSON(), nullable=False),
            sa.Column("payload", sa.JSON(), nullable=False),
            sa.Column("last_error", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_inngest_events_event_id", "inngest_events", ["event_id"], unique=True)
        op.create_index("ix_inngest_events_name", "inngest_events", ["name"])


def downgrade() -> None:
    pass
