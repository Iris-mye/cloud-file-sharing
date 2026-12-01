from logging.config import fileConfig

from alembic import context

from app.core.database import Base, engine
from app.core.config import settings
from app.models.file import FileRecord
from app.models.log import OperationLog
from app.models.system_attribute import SystemAttribute
from app.models.user_attribute_revoke import AttributeRevoke
from app.models.user_extra_attribute import UserExtraAttribute
from app.modules.user.models import User

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata
config.set_main_option(
    "sqlalchemy.url",
    settings.database_url.render_as_string(hide_password=False),
)


def run_migrations_offline() -> None:
    """Run migrations without opening a database connection."""
    context.configure(
        url=engine.url.render_as_string(hide_password=False),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations with the application's configured database engine."""
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
