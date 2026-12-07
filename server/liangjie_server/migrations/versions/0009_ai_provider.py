"""Which AI answered each request (the local model is free and doesn't count against the limit).

Revision ID: 0009_ai_provider
Revises: 0008_stroke_score
Create Date: 2026-12-07
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009_ai_provider"
down_revision: str | None = "0008_stroke_score"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("ai_calls") as batch:
        batch.add_column(sa.Column("provider", sa.String(8), nullable=False, server_default="gemini"))


def downgrade() -> None:
    with op.batch_alter_table("ai_calls") as batch:
        batch.drop_column("provider")
