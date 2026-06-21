"""initial postgres memory schema

Revision ID: 20260617_0001
Revises:
Create Date: 2026-06-17
"""

from __future__ import annotations

from alembic import op

from app import models  # noqa: F401
from app.db.session import Base

revision = "20260617_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    Base.metadata.create_all(bind=bind)

    if bind.dialect.name == "postgresql":
        op.execute(
            """
            CREATE INDEX IF NOT EXISTS ix_decision_records_embedding_vector_hnsw
            ON decision_records
            USING hnsw (embedding_vector vector_cosine_ops)
            """
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP INDEX IF EXISTS ix_decision_records_embedding_vector_hnsw")
    Base.metadata.drop_all(bind=bind)
