"""Database engine, sessions and migrations: SQLite on the PC, Postgres in the cloud."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, event, text

_PACKAGE_DIR = Path(__file__).resolve().parent


def normalise_url(database_url: str) -> str:
    """Hosts hand out postgres:// addresses; SQLAlchemy wants the psycopg 3 driver named."""
    for prefix in ("postgres://", "postgresql://"):
        if database_url.startswith(prefix):
            return "postgresql+psycopg://" + database_url[len(prefix) :]
    return database_url


def make_engine(database_url: str) -> Engine:
    database_url = normalise_url(database_url)
    if database_url.startswith("sqlite"):
        engine = create_engine(database_url, connect_args={"check_same_thread": False})
    else:
        # A free cloud database sleeps when idle and drops connections: check each one before use.
        engine = create_engine(database_url, pool_pre_ping=True, pool_size=3, max_overflow=2, pool_recycle=240)

    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def _sqlite_pragmas(dbapi_connection, _record) -> None:  # type: ignore[no-untyped-def]
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()

    return engine


def run_migrations(database_url: str) -> None:
    """Bring the database schema up to date. Safe to run on every start."""
    config = Config(str(_PACKAGE_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(_PACKAGE_DIR / "migrations"))
    # ConfigParser treats % as interpolation, and passwords in URLs are percent-encoded.
    config.set_main_option("sqlalchemy.url", normalise_url(database_url).replace("%", "%%"))
    command.upgrade(config, "head")


def database_ok(engine: Engine) -> bool:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except Exception:  # noqa: BLE001 - any failure means "not ok" for the health check
        return False
