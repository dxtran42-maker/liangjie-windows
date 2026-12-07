"""The cloud server: one account behind a setup code, sign-in limits, and secrets from the host."""

import pytest
from fastapi.testclient import TestClient

from liangjie_server.db import normalise_url
from liangjie_server.main import create_app

SECRET = "s" * 40
CODE = "plum-blossom-river"
KEY = "AIzaTESTKEY_abcdefghijklmnop1234"
ACCOUNT = {"username": "viet", "password": "correct horse", "display_name": "Viet"}


class FakeGemini:
    def __init__(self):
        self.keys = []

    def __call__(self, key, model, system, contents, schema=None):
        self.keys.append(key)
        return "你好"


@pytest.fixture
def cloud(make_settings):
    app = create_app(make_settings(mode="cloud", jwt_secret=SECRET, setup_code=CODE, gemini_api_key=KEY, auto_backup=True))
    with TestClient(app) as client:
        yield client
    app.state.engine.dispose()


def _register(client, **extra):
    return client.post("/v1/auth/register", json={**ACCOUNT, **extra})


def test_cloud_mode_refuses_to_start_without_a_signing_key(make_settings):
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        create_app(make_settings(mode="cloud", jwt_secret="short"))


def test_one_account_and_only_with_the_setup_code(cloud):
    status = cloud.get("/v1/auth/status").json()
    assert status == {"has_users": False, "can_register": True, "cloud": True}
    assert _register(cloud).status_code == 403
    assert _register(cloud, setup_code="wrong-code").status_code == 403
    assert _register(cloud, setup_code=CODE).status_code == 201
    assert cloud.get("/v1/auth/status").json()["can_register"] is False
    other = {**ACCOUNT, "username": "someone", "setup_code": CODE}
    response = cloud.post("/v1/auth/register", json=other)
    assert response.status_code == 403 and "new accounts" in response.json()["detail"]


def test_no_setup_code_means_no_accounts(make_settings):
    app = create_app(make_settings(mode="cloud", jwt_secret=SECRET, setup_code=""))
    with TestClient(app) as client:
        assert client.get("/v1/auth/status").json()["can_register"] is False
        assert _register(client, setup_code="").status_code == 403
    app.state.engine.dispose()


def test_guessing_the_setup_code_is_limited(cloud):
    for _ in range(5):
        assert _register(cloud, setup_code="guess").status_code == 403
    # Locked now: even the right code waits, so guessing gains nothing.
    assert _register(cloud, setup_code=CODE).status_code == 429


def test_sign_in_pauses_after_five_wrong_passwords(cloud):
    _register(cloud, setup_code=CODE)
    wrong = {"username": "viet", "password": "wrong password"}
    for _ in range(5):
        assert cloud.post("/v1/auth/login", json=wrong).status_code == 401
    locked = cloud.post("/v1/auth/login", json={"username": "viet", "password": "correct horse"})
    assert locked.status_code == 429 and "15 minutes" in locked.json()["detail"]
    assert int(locked.headers["retry-after"]) > 800


def test_a_right_password_resets_the_count(client):
    client.post("/v1/auth/register", json=ACCOUNT)
    wrong = {"username": "viet", "password": "wrong password"}
    for _ in range(4):
        client.post("/v1/auth/login", json=wrong)
    assert client.post("/v1/auth/login", json={"username": "viet", "password": "correct horse"}).status_code == 200
    for _ in range(4):
        assert client.post("/v1/auth/login", json=wrong).status_code == 401


def test_tokens_are_signed_with_the_host_secret(cloud, make_settings):
    token = _register(cloud, setup_code=CODE).json()["access_token"]
    # A second server process with the same secret accepts the same sign-in (restarts keep you signed in).
    app = create_app(make_settings(mode="cloud", jwt_secret=SECRET))
    with TestClient(app) as again:
        assert again.get("/v1/users/me", headers={"Authorization": f"Bearer {token}"}).status_code == 200
    app.state.engine.dispose()


def test_gemini_key_comes_from_the_host_and_cannot_be_changed(cloud):
    token = _register(cloud, setup_code=CODE).json()["access_token"]
    cloud.headers["Authorization"] = f"Bearer {token}"
    status = cloud.get("/v1/ai/status").json()
    assert status["has_key"] is True and status["key_hint"] == "1234" and status["key_editable"] is False
    assert KEY not in cloud.get("/v1/ai/status").text
    assert cloud.put("/v1/ai/key", json={"key": "AIzaOTHERKEY_abcdefghijklmnop99"}).status_code == 403
    assert cloud.delete("/v1/ai/key").status_code == 403
    fake = FakeGemini()
    cloud.app.state.gemini = fake
    assert cloud.post("/v1/ai/check").json()["reply"] == "你好"
    assert fake.keys == [KEY]


def test_the_cloud_caps_daily_ai_requests(make_settings):
    app = create_app(make_settings(mode="cloud", jwt_secret=SECRET, setup_code=CODE, gemini_api_key=KEY, ai_daily_cap=2))
    with TestClient(app) as client:
        token = _register(client, setup_code=CODE).json()["access_token"]
        client.headers["Authorization"] = f"Bearer {token}"
        client.patch("/v1/users/me", json={"settings": {"ai_daily_limit": 500}})
        assert client.get("/v1/ai/status").json()["daily_limit"] == 2
        client.app.state.gemini = FakeGemini()
        assert client.post("/v1/ai/check").status_code == 200
        assert client.post("/v1/ai/check").status_code == 200
        assert client.post("/v1/ai/check").status_code == 429
    app.state.engine.dispose()


def test_health_reports_the_mode_and_security_headers_are_set(cloud, client):
    response = cloud.get("/v1/health")
    assert response.json()["mode"] == "cloud" and response.json()["database"] == "ok"
    assert response.headers["x-frame-options"] == "DENY" and "max-age" in response.headers["strict-transport-security"]
    local = client.get("/v1/health")
    assert local.json()["mode"] == "local" and "strict-transport-security" not in local.headers


def test_pc_keeps_open_registration_and_editable_key(auth_client):
    assert auth_client.get("/v1/auth/status").json() == {"has_users": True, "can_register": True, "cloud": False}
    assert auth_client.get("/v1/ai/status").json()["key_editable"] is True


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("postgres://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
        ("postgresql://u:p@host/db?sslmode=require", "postgresql+psycopg://u:p@host/db?sslmode=require"),
        ("postgresql+psycopg://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
        ("sqlite:///x.db", "sqlite:///x.db"),
    ],
)
def test_host_database_addresses_are_normalised(given, expected):
    assert normalise_url(given) == expected


def test_the_cloud_always_uses_gemini(cloud):
    token = _register(cloud, setup_code=CODE).json()["access_token"]
    cloud.headers["Authorization"] = f"Bearer {token}"
    # The PC's choice of the local model syncs to the cloud, which has no Ollama.
    cloud.patch("/v1/users/me", json={"settings": {"ai_provider": "local"}})
    assert cloud.get("/v1/ai/status").json()["provider"] == "gemini"
    fake = FakeGemini()
    cloud.app.state.gemini = fake
    assert cloud.post("/v1/ai/check").status_code == 200 and fake.keys == [KEY]
