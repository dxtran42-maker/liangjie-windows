import pytest
from fastapi.testclient import TestClient

from liangjie_server.config import Settings
from liangjie_server.main import create_app


@pytest.fixture(scope="session")
def content_db(tmp_path_factory):
    """One database with the course content imported, copied for each test (the import takes a moment)."""
    folder = tmp_path_factory.mktemp("seed")
    settings = Settings(database_url=f"sqlite:///{(folder / 'seed.db').as_posix()}", data_dir=str(folder), secret_store="memory", ollama_url="http://127.0.0.1:9")
    app = create_app(settings)
    app.state.engine.dispose()
    return folder / "seed.db"


@pytest.fixture
def client(tmp_path, content_db):
    import shutil

    shutil.copy(content_db, tmp_path / "test.db")
    settings = Settings(database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}", data_dir=str(tmp_path), secret_store="memory", ollama_url="http://127.0.0.1:9")
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def auth_client(client):
    response = client.post(
        "/v1/auth/register",
        json={"username": "viet", "password": "correct horse", "display_name": "Viet"},
    )
    assert response.status_code == 201, response.text
    client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
    return client
