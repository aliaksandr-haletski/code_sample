import os
from logging.config import fileConfig

from alembic import context
from alembic.script import ScriptDirectory
from sqlalchemy import engine_from_config, pool

# Import your models
from server.core.postgres.models.base_model import BaseModel

from server.user.models.user import User
from server.payment.models.payment import Payment
from server.firebase_notification.models.firebase_notification import (
    PushNotificationFirebaseSQL,
)
from server.apns_notification.models.apns_notification import (
    PushNotificationAPNSSQL,
)
from server.book.models.book import Book


# Retrieve the Alembic configuration
config = context.config

# Set up logging
fileConfig(config.config_file_name)

# Set metadata for Alembic
target_metadata = BaseModel.metadata  # Use the metadata from one of your models
# Alternatively, if metadata is combined, use:
# from server.postgres.models.base_model import Base
# target_metadata = Base.metadata


def get_url():
    user = os.getenv("POSTGRES_USER", "myuser")
    password = os.getenv("POSTGRES_PASSWORD", "mypassword")
    server = os.getenv(
        "POSTGRES_SERVER", "localhost"
    )  # or use the container name if you prefer
    port = os.getenv("POSTGRES_PORT", "5432")
    db = os.getenv("POSTGRES_DB", "mydatabase")
    return f"postgresql+psycopg2://{user}:{password}@{server}:{port}/{db}"


def get_next_serial_number(migrations_dir):
    if not os.path.exists(migrations_dir):
        print(f"Migrations directory {migrations_dir} does not exist")
        return 1

    files = os.listdir(migrations_dir)
    migration_files = [f for f in files if f.endswith(".py") and f.split("_")[0].isdigit()]
    print(f"Migration files: {migration_files}")
    if not migration_files:
        print(f"No migration files found in {migrations_dir}")
        return 1

    serial_numbers = [int(f.split("_")[0]) for f in migration_files]
    return max(serial_numbers) + 1


def process_revision_directives(context, revision, directives):
    # Add number to revision id
    migrations_dir = os.path.join(os.path.dirname(__file__), "versions")
    next_serial_number = get_next_serial_number(migrations_dir)

    # Modify the file name
    for directive in directives:
        # Keep original revision id after the serial number
        original_rev_id = directive.rev_id
        directive.rev_id = f"{next_serial_number}_{original_rev_id}"


def run_migrations_offline():
    """Run migrations in 'offline' mode."""
    url = get_url()
    context.configure(
        url=url, target_metadata=target_metadata, literal_binds=True, compare_type=True
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    """Run migrations in 'online' mode."""
    configuration = config.get_section(config.config_ini_section)
    configuration["sqlalchemy.url"] = get_url()
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            process_revision_directives=process_revision_directives
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
