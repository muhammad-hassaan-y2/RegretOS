"""repair legacy memory schema

Revision ID: 20260618_0003
Revises: 20260617_0002
Create Date: 2026-06-18
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20260618_0003"
down_revision = "20260617_0002"
branch_labels = None
depends_on = None


def _columns(table_name: str) -> set[str]:
    bind = op.get_bind()
    return {column["name"] for column in sa.inspect(bind).get_columns(table_name)}


def _column_type_name(table_name: str, column_name: str) -> str:
    bind = op.get_bind()
    for column in sa.inspect(bind).get_columns(table_name):
        if column["name"] == column_name:
            return str(column["type"]).lower()
    return ""


def _add_column_if_missing(table_name: str, column: sa.Column) -> None:
    if column.name not in _columns(table_name):
        op.add_column(table_name, column)


def upgrade() -> None:
    bind = op.get_bind()

    if sa.inspect(bind).has_table("baselines"):
        _add_column_if_missing("baselines", sa.Column("id", sa.String(length=36), nullable=True))
        _add_column_if_missing("baselines", sa.Column("avg_sleep_hours", sa.Float(), nullable=True))
        _add_column_if_missing("baselines", sa.Column("min_sleep_hours", sa.Float(), nullable=True))
        _add_column_if_missing("baselines", sa.Column("current_open_commitments", sa.Integer(), nullable=True))
        _add_column_if_missing("baselines", sa.Column("weekly_deep_work_hours", sa.Float(), nullable=True))
        _add_column_if_missing("baselines", sa.Column("weekly_creative_output_score", sa.Integer(), nullable=True))
        _add_column_if_missing("baselines", sa.Column("current_cognitive_load", sa.Integer(), nullable=True))
        _add_column_if_missing("baselines", sa.Column("stress_threshold", sa.Integer(), nullable=True))
        _add_column_if_missing("baselines", sa.Column("focus_threshold", sa.Integer(), nullable=True))
        _add_column_if_missing("baselines", sa.Column("overload_signals", sa.JSON(), nullable=True))
        _add_column_if_missing("baselines", sa.Column("calibration_answers", sa.JSON(), nullable=True))
        _add_column_if_missing("baselines", sa.Column("baseline_snapshot", sa.JSON(), nullable=True))
        _add_column_if_missing("baselines", sa.Column("created_at", sa.DateTime(timezone=True), nullable=True))

        if bind.dialect.name == "postgresql":
            if "char" in _column_type_name("baselines", "updated_at") or "text" in _column_type_name("baselines", "updated_at"):
                op.execute("ALTER TABLE baselines ALTER COLUMN updated_at TYPE timestamp with time zone USING now()")
            op.execute("UPDATE baselines SET id = md5(random()::text || clock_timestamp()::text) WHERE id IS NULL")
            op.execute("UPDATE baselines SET stress_threshold = 7 WHERE stress_threshold IS NULL")
            op.execute("UPDATE baselines SET focus_threshold = 5 WHERE focus_threshold IS NULL")
            op.execute("UPDATE baselines SET overload_signals = '[]'::json WHERE overload_signals IS NULL")
            op.execute("UPDATE baselines SET calibration_answers = '[]'::json WHERE calibration_answers IS NULL")
            op.execute("UPDATE baselines SET baseline_snapshot = '{}'::json WHERE baseline_snapshot IS NULL")
            op.execute("UPDATE baselines SET created_at = COALESCE(updated_at, now()) WHERE created_at IS NULL")

    if sa.inspect(bind).has_table("trajectories"):
        _add_column_if_missing("trajectories", sa.Column("option_key", sa.String(length=1), nullable=True))
        _add_column_if_missing("trajectories", sa.Column("option_label", sa.String(length=120), nullable=True))
        _add_column_if_missing("trajectories", sa.Column("track", sa.String(length=24), nullable=True))
        _add_column_if_missing("trajectories", sa.Column("confidence_score", sa.Integer(), nullable=True))
        _add_column_if_missing("trajectories", sa.Column("pattern_evidence", sa.JSON(), nullable=True))
        _add_column_if_missing("trajectories", sa.Column("insight", sa.Text(), nullable=True))
        _add_column_if_missing("trajectories", sa.Column("weeks", sa.JSON(), nullable=True))

        if bind.dialect.name == "postgresql":
            op.execute("UPDATE trajectories SET option_key = 'A' WHERE option_key IS NULL")
            op.execute("UPDATE trajectories SET option_label = 'Legacy option' WHERE option_label IS NULL")
            op.execute("UPDATE trajectories SET track = 'realistic' WHERE track IS NULL")
            op.execute("UPDATE trajectories SET confidence_score = 25 WHERE confidence_score IS NULL")
            op.execute("UPDATE trajectories SET pattern_evidence = '[]'::json WHERE pattern_evidence IS NULL")
            op.execute("UPDATE trajectories SET insight = 'Legacy trajectory imported before the six-track model.' WHERE insight IS NULL")
            op.execute("UPDATE trajectories SET weeks = '[]'::json WHERE weeks IS NULL")


def downgrade() -> None:
    pass
