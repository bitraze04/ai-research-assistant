from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

import app.domain.entities  # noqa: F401  (register all models on Base.metadata)
from app.core.Config import get_settings
from app.domain.entities.base import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# An explicitly passed URL (e.g. in tests) wins over application settings.
if not config.get_main_option("sqlalchemy.url"):
    config.set_main_option("sqlalchemy.url", get_settings().database_url.replace("%", "%%"))

target_metadata = Base.metadata

# PostgreSQL-only search structures, created by migration 0005. The models don't
# declare them (SQLite can't build them), so autogenerate must not drop them.
POSTGRES_ONLY = {"ix_document_chunks_embedding_hnsw", "ix_document_chunks_content_tsv", "content_tsv"}


def include_object(obj, name, type_, reflected, compare_to) -> bool:
    return name not in POSTGRES_ONLY


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        include_object=include_object,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            include_object=include_object,
            render_as_batch=connection.dialect.name == "sqlite",
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
