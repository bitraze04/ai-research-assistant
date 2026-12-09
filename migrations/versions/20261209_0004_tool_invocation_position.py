"""order of tool calls within a turn

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-09
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("tool_invocations") as batch:
        batch.add_column(sa.Column("position", sa.Integer(), server_default="0", nullable=False))
        batch.create_index(batch.f("ix_tool_invocations_message_id"), ["message_id"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("tool_invocations") as batch:
        batch.drop_index(batch.f("ix_tool_invocations_message_id"))
        batch.drop_column("position")
