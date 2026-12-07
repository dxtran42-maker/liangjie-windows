"""Test fixtures.

By default every test runs on its own copy of a SQLite database with the course
content already imported. Set LIANGJIE_TEST_POSTGRES to a Postgres server URL
(for example postgresql://user:pass@localhost/postgres) to run the same tests
on Postgres, as the cloud server does: each test then gets its own database,
cloned from a seeded template.
"""

import os
import shutil
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from liangjie_server.config import Settings
from liangjie_server.db import normalise_url
from liangjie_server.main import create_app

POSTGRES = os.environ.get("LIANGJIE_TEST_POSTGRES", "")
TEMPLATE = "liangjie_test_seed"
# Nothing listens here, so tests never reach a real Ollama.
OLLAMA_OFF = "http://127.0.0.1:9"


def _admin_engine():
    return create_engine(normalise_url(POSTGRES), isolation_level="AUTOCOMMIT")


def _database_url(name: str) -> str:
    return make_url(normalise_url(POSTGRES)).set(database=name).render_as_string(hide_password=False)


@pytest.fixture(scope="session")
def content_db(tmp_path_factory):
    """One database with the course content imported, copied for each test (the import takes a moment)."""
    folder = tmp_path_factory.mktemp("seed")
    if POSTGRES:
        admin = _admin_engine()
        with admin.connect() as connection:
            connection.execute(text(f"DROP DATABASE IF EXISTS {TEMPLATE} WITH (FORCE)"))
            connection.execute(text(f"CREATE DATABASE {TEMPLATE}"))
        settings = Settings(database_url=_database_url(TEMPLATE), data_dir=str(folder), secret_store="memory", auto_backup=False, ollama_url=OLLAMA_OFF)
        create_app(settings).state.engine.dispose()
        yield TEMPLATE
        with admin.connect() as connection:
            connection.execute(text(f"DROP DATABASE IF EXISTS {TEMPLATE} WITH (FORCE)"))
        admin.dispose()
        return
    settings = Settings(database_url=f"sqlite:///{(folder / 'seed.db').as_posix()}", data_dir=str(folder), secret_store="memory", ollama_url=OLLAMA_OFF)
    app = create_app(settings)
    app.state.engine.dispose()
    yield folder / "seed.db"


@pytest.fixture
def make_database(tmp_path, content_db):
    """Makes fresh databases with the course content in them, one per call; removed after the test."""
    made: list[str] = []

    def make() -> str:
        if POSTGRES:
            name = f"liangjie_test_{uuid.uuid4().hex[:12]}"
            with _admin_engine().connect() as connection:
                connection.execute(text(f"CREATE DATABASE {name} TEMPLATE {content_db}"))
            made.append(name)
            return _database_url(name)
        path = tmp_path / f"test-{len(made)}.db"
        shutil.copy(content_db, path)
        made.append(str(path))
        return f"sqlite:///{path.as_posix()}"

    yield make
    if POSTGRES:
        admin = _admin_engine()
        with admin.connect() as connection:
            for name in made:
                connection.execute(text(f"DROP DATABASE IF EXISTS {name} WITH (FORCE)"))
        admin.dispose()


@pytest.fixture
def database_url(make_database):
    """A fresh database for one test, with the course content in it."""
    return make_database()


@pytest.fixture
def make_settings(tmp_path, database_url):
    """Settings for a test app on this test's database; keyword arguments override."""

    def make(**overrides) -> Settings:
        values = {"database_url": database_url, "data_dir": str(tmp_path), "secret_store": "memory"}
        if POSTGRES:
            values["auto_backup"] = False
        return Settings(**{**values, **overrides})

    return make


@pytest.fixture
def client(make_settings):
    app = create_app(make_settings())
    with TestClient(app) as test_client:
        yield test_client
    app.state.engine.dispose()


@pytest.fixture
def auth_client(client):
    response = client.post(
        "/v1/auth/register",
        json={"username": "viet", "password": "correct horse", "display_name": "Viet"},
    )
    assert response.status_code == 201, response.text
    client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
    return client
