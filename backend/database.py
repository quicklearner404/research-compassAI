import logging
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event, inspect
from sqlalchemy.orm import declarative_base, sessionmaker

from config import DATABASE_URL

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BASELINE_REVISION = "0001"

connect_args = (
    {"check_same_thread": False}
    if DATABASE_URL.startswith("sqlite")
    else {}
)

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
)

if DATABASE_URL.startswith("sqlite"):

    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, _record):
        # SQLite ignores FOREIGN KEY / ON DELETE CASCADE unless asked.
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

# Base class for all database models
Base = declarative_base()


def _alembic_config() -> Config:
    return Config(str(PROJECT_ROOT / "alembic.ini"))


def run_migrations() -> None:
    """
    Bring the database schema up to date.

    Databases created before migrations existed (tables present, no
    alembic_version table) are stamped at the baseline first, so their data
    is kept and only the newer migrations run.
    """
    config = _alembic_config()
    tables = set(inspect(engine).get_table_names())

    if "sessions" in tables and "alembic_version" not in tables:
        logger.info("Existing database without migration history: stamping baseline")
        command.stamp(config, BASELINE_REVISION)

    command.upgrade(config, "head")
