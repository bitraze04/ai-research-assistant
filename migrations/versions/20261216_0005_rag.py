"""document files, searchable chunks and message citations

On PostgreSQL this needs the pgvector extension. If the database user may not
create extensions, run `CREATE EXTENSION vector;` as a superuser first.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-16
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

BIG_ID = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def _ensure_pgvector(conn: sa.Connection) -> None:
    if conn.scalar(sa.text("SELECT 1 FROM pg_extension WHERE extname = 'vector'")):
        return
    try:
        with conn.begin_nested():
            conn.execute(sa.text("CREATE EXTENSION vector"))
    except sa.exc.DBAPIError as exc:
        raise RuntimeError(
            "This migration needs the pgvector extension. Install pgvector, then run "
            "'CREATE EXTENSION vector;' in this database as a superuser. See 'Install pgvector' in README.md."
        ) from exc


def upgrade() -> None:
    conn = op.get_bind()
    is_postgres = conn.dialect.name == "postgresql"
    if is_postgres:
        _ensure_pgvector(conn)

    with op.batch_alter_table("documents") as batch:
        batch.add_column(sa.Column("storage_key", sa.String(length=100), nullable=True))
        batch.add_column(sa.Column("sha256", sa.String(length=64), nullable=True))
        batch.add_column(sa.Column("page_count", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("chunk_count", sa.Integer(), server_default="0", nullable=False))
        batch.add_column(sa.Column("error_message", sa.String(length=500), nullable=True))
        batch.add_column(sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True))
        batch.add_column(sa.Column("embedding_model", sa.String(length=200), nullable=True))
        batch.create_unique_constraint(op.f("uq_documents_user_id"), ["user_id", "sha256"])

    op.create_table(
        "document_chunks",
        sa.Column("id", BIG_ID, autoincrement=True, nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("heading", sa.String(length=300), nullable=True),
        sa.Column("page_start", sa.Integer(), nullable=True),
        sa.Column("page_end", sa.Integer(), nullable=True),
        sa.Column("embedding", Vector(384).with_variant(sa.JSON(), "sqlite"), nullable=False),
        sa.ForeignKeyConstraint(
            ["document_id"], ["documents.id"],
            name=op.f("fk_document_chunks_document_id_documents"), ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_document_chunks_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_document_chunks")),
    )
    op.create_index(op.f("ix_document_chunks_document_id"), "document_chunks", ["document_id"], unique=False)
    op.create_index(op.f("ix_document_chunks_user_id"), "document_chunks", ["user_id"], unique=False)
    if is_postgres:
        op.execute(
            "CREATE INDEX ix_document_chunks_embedding_hnsw ON document_chunks "
            "USING hnsw (embedding vector_cosine_ops)"
        )
        # Stored, because ranking would otherwise re-parse every matching passage.
        op.execute(
            "ALTER TABLE document_chunks ADD COLUMN content_tsv tsvector "
            "GENERATED ALWAYS AS (to_tsvector('english'::regconfig, content)) STORED"
        )
        op.execute("CREATE INDEX ix_document_chunks_content_tsv ON document_chunks USING gin (content_tsv)")

    op.create_table(
        "message_citations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("message_id", BIG_ID, nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=True),
        sa.Column("marker", sa.Integer(), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("heading", sa.String(length=300), nullable=True),
        sa.Column("page_start", sa.Integer(), nullable=True),
        sa.Column("page_end", sa.Integer(), nullable=True),
        sa.Column("snippet", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["message_id"], ["messages.id"],
            name=op.f("fk_message_citations_message_id_messages"), ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["document_id"], ["documents.id"],
            name=op.f("fk_message_citations_document_id_documents"), ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_message_citations")),
        sa.UniqueConstraint("message_id", "marker", name=op.f("uq_message_citations_message_id")),
    )
    op.create_index(op.f("ix_message_citations_document_id"), "message_citations", ["document_id"], unique=False)


def downgrade() -> None:
    op.drop_table("message_citations")
    op.drop_table("document_chunks")
    with op.batch_alter_table("documents") as batch:
        batch.drop_constraint(op.f("uq_documents_user_id"), type_="unique")
        for column in (
            "embedding_model", "processed_at", "error_message", "chunk_count", "page_count", "sha256", "storage_key",
        ):
            batch.drop_column(column)
    # The vector extension is left installed: other tables may use it.
