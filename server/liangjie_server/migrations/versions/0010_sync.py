"""Sync between devices: shared ids, change numbers, deletions and the PC's sync state.

Revision ID: 0010_sync
Revises: 0009_ai_provider
Create Date: 2026-12-07
"""
from collections.abc import Sequence
from uuid import uuid4

import sqlalchemy as sa
from alembic import op

revision: str = "0010_sync"
down_revision: str | None = "0009_ai_provider"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

WITH_UID = ["review_log", "practice_attempts", "test_results", "ai_calls", "chat_messages", "generated_readings", "word_examples"]
WITH_REV = ["users", "cards", "study_sessions", "weekly_reviews", *WITH_UID]


def upgrade() -> None:
    bind = op.get_bind()
    for table in WITH_REV:
        with op.batch_alter_table(table) as batch:
            batch.add_column(sa.Column("rev", sa.Integer(), nullable=False, server_default="0"))
            if table in WITH_UID:
                batch.add_column(sa.Column("uid", sa.String(36), nullable=True))
            if table == "users":
                batch.add_column(sa.Column("settings_stamps", sa.JSON(), nullable=True))
        # Everything already on this device counts as one change, to send on the first sync.
        bind.execute(sa.text(f"UPDATE {table} SET rev = 1"))
        if table in WITH_UID:
            ids = [row[0] for row in bind.execute(sa.text(f"SELECT id FROM {table}"))]
            for row_id in ids:
                bind.execute(sa.text(f"UPDATE {table} SET uid = :uid WHERE id = :id"), {"uid": str(uuid4()), "id": row_id})
            with op.batch_alter_table(table) as batch:
                batch.alter_column("uid", existing_type=sa.String(36), nullable=False)
            op.create_index(f"ix_{table}_uid", table, ["uid"], unique=True)
        op.create_index(f"ix_{table}_rev", table, ["rev"])
    bind.execute(sa.text("UPDATE users SET settings_stamps = '{}'"))
    with op.batch_alter_table("users") as batch:
        batch.alter_column("settings_stamps", existing_type=sa.JSON(), nullable=False)

    op.create_table(
        "sync_counter",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("value", sa.Integer(), nullable=False),
    )
    bind.execute(sa.text("INSERT INTO sync_counter (id, value) VALUES (1, 1)"))
    op.create_table(
        "sync_tombstones",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("key", sa.String(80), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("rev", sa.Integer(), nullable=False, index=True),
        sa.UniqueConstraint("user_id", "kind", "key"),
    )
    op.create_table(
        "sync_meta",
        sa.Column("key", sa.String(40), primary_key=True),
        sa.Column("value", sa.Text(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("sync_meta")
    op.drop_table("sync_tombstones")
    op.drop_table("sync_counter")
    for table in reversed(WITH_REV):
        op.drop_index(f"ix_{table}_rev", table)
        if table in WITH_UID:
            op.drop_index(f"ix_{table}_uid", table)
        with op.batch_alter_table(table) as batch:
            batch.drop_column("rev")
            if table in WITH_UID:
                batch.drop_column("uid")
            if table == "users":
                batch.drop_column("settings_stamps")
