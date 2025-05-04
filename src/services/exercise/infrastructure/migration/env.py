from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from src.services.exercise.infrastructure.models.models import Base

# this is the Alembic Config object
print("Tables in metadata:", Base.metadata.tables.keys())

# this is the Alembic Config object
config = context.config

# interpret the config file for Python logging
fileConfig(config.config_file_name)

# Import service models
import sys
from pathlib import Path

# Add project root to Python path
project_root = str(Path(__file__).parent.parent.parent.parent.parent)
sys.path.insert(0, project_root)

# Import the service models
from src.services.article_collector.infrastructure.models.models import Base

target_metadata = Base.metadata

def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, 
            target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
