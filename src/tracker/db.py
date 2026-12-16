"""Database engine and migrations."""

from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, make_url

MIGRATIONS_DIR = Path(__file__).parent / "migrations"


def _ensure_sqlite_dir(database_url: str) -> None:
    url = make_url(database_url)
    if url.get_backend_name() != "sqlite":
        return
    database = url.database
    if database and database != ":memory:":
        Path(database).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)


def get_engine(database_url: str) -> Engine:
    _ensure_sqlite_dir(database_url)
    return create_engine(database_url, future=True)


def alembic_config(database_url: str) -> Config:
    cfg = Config()
    cfg.set_main_option("script_location", str(MIGRATIONS_DIR))
    # ConfigParser interpolation: escape percent signs in URLs.
    cfg.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    return cfg


def init_db(database_url: str) -> str | None:
    """Create the database if needed and apply all migrations. Safe to run repeatedly.

    Returns the current schema revision.
    """
    _ensure_sqlite_dir(database_url)
    command.upgrade(alembic_config(database_url), "head")
    return current_revision(database_url)


def current_revision(database_url: str) -> str | None:
    engine = get_engine(database_url)
    try:
        with engine.connect() as conn:
            return MigrationContext.configure(conn).get_current_revision()
    finally:
        engine.dispose()
