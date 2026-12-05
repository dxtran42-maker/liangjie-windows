import pytest
from fastapi.testclient import TestClient

from liangjie_server.config import Settings
from liangjie_server.main import create_app


@pytest.fixture
def client(tmp_path):
    settings = Settings(database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    with TestClient(create_app(settings)) as test_client:
        yield test_client
