from pathlib import Path

from alembic import command
from alembic.config import Config

import liangjie_server
from liangjie_server.db import run_migrations


def test_models_match_migrations(tmp_path):
    """Fails when a model changes without a new Alembic migration."""
    url = f"sqlite:///{(tmp_path / 'm.db').as_posix()}"
    run_migrations(url)
    package = Path(liangjie_server.__file__).parent
    config = Config(str(package / "alembic.ini"))
    config.set_main_option("script_location", str(package / "migrations"))
    config.set_main_option("sqlalchemy.url", url)
    command.check(config)


def test_existing_records_get_sync_ids_when_upgrading(tmp_path):
    """A PC that already has data gets shared ids and counts everything as one change to send."""
    from sqlalchemy import create_engine, text

    url = f"sqlite:///{(tmp_path / 'old.db').as_posix()}"
    package = Path(liangjie_server.__file__).parent
    config = Config(str(package / "alembic.ini"))
    config.set_main_option("script_location", str(package / "migrations"))
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "0009_ai_provider")
    engine = create_engine(url)
    with engine.begin() as connection:
        connection.execute(text("INSERT INTO users (id, username, password_hash, display_name, settings, created_at) "
                                "VALUES (1, 'viet', 'x', 'Viet', '{}', '2026-12-01 00:00:00')"))
        for item in ("学", "写"):
            connection.execute(text("INSERT INTO practice_attempts (user_id, kind, item, mode, correct, value, expected, at) "
                                    "VALUES (1, 'writing', :item, 'memory', 1, 0, 0, '2026-12-01 00:00:00')"), {"item": item})
    run_migrations(url)
    with engine.connect() as connection:
        rows = connection.execute(text("SELECT uid, rev FROM practice_attempts")).all()
        assert len({uid for uid, _ in rows}) == 2 and all(len(uid) == 36 and rev == 1 for uid, rev in rows)
        assert connection.execute(text("SELECT rev, settings_stamps FROM users")).one() == (1, "{}")
        assert connection.execute(text("SELECT value FROM sync_counter")).scalar() == 1
    engine.dispose()
