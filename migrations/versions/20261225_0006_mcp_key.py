"""key for connecting AI apps over MCP

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch:
        batch.add_column(sa.Column("mcp_key_hash", sa.String(length=64), nullable=True))
        batch.add_column(sa.Column("mcp_key_created_at", sa.DateTime(timezone=True), nullable=True))
        batch.create_index(batch.f("ix_users_mcp_key_hash"), ["mcp_key_hash"], unique=True)


def downgrade() -> None:
    with op.batch_alter_table("users") as batch:
        batch.drop_index(batch.f("ix_users_mcp_key_hash"))
        batch.drop_column("mcp_key_created_at")
        batch.drop_column("mcp_key_hash")
