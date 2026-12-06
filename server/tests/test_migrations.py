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
