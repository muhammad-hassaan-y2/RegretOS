"""add memory attachments

Revision ID: 20260617_0002
Revises: 20260617_0001
Create Date: 2026-06-17
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

from app.core.config import settings
from app.db.types import Vector

revision = "20260617_0002"
down_revision = "20260617_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("memory_attachments"):
        op.create_table(
            "memory_attachments",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("title", sa.String(length=180), nullable=False),
            sa.Column("source_type", sa.String(length=40), nullable=False),
            sa.Column("content_text", sa.Text(), nullable=False),
            sa.Column("source_metadata", sa.JSON(), nullable=False),
            sa.Column("embedding", sa.JSON(), nullable=False),
            sa.Column("embedding_vector", Vector(settings.embedding_dimensions), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
    indexes = {item["name"] for item in inspector.get_indexes("memory_attachments")}
    if "ix_memory_attachments_user_id" not in indexes:
        op.create_index("ix_memory_attachments_user_id", "memory_attachments", ["user_id"])

    if bind.dialect.name == "postgresql":
        op.execute(
            """
            CREATE INDEX IF NOT EXISTS ix_memory_attachments_embedding_vector_hnsw
            ON memory_attachments
            USING hnsw (embedding_vector vector_cosine_ops)
            """
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP INDEX IF EXISTS ix_memory_attachments_embedding_vector_hnsw")
    op.drop_index("ix_memory_attachments_user_id", table_name="memory_attachments")
    op.drop_table("memory_attachments")
