"""The phone app on the cloud server: cookie sign-in, the served app, offline pushes."""

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from liangjie_server.main import create_app

SECRET = "s" * 40
CODE = "plum-blossom-river"
WEB = {"X-LiangJie-Web": "1"}
ACCOUNT = {"username": "viet", "password": "correct horse", "display_name": "Viet", "setup_code": CODE}


@pytest.fixture
def web_dir(tmp_path):
    folder = tmp_path / "web"
    (folder / "assets").mkdir(parents=True)
    (folder / "index.html").write_text("<!doctype html><title>LiangJie</title>", encoding="utf-8")
    (folder / "sw.js").write_text("self.addEventListener('fetch', () => {});", encoding="utf-8")
    (folder / "assets" / "app-123.js").write_text("console.log(1)", encoding="utf-8")
    return folder


@pytest.fixture
def phone(make_settings, web_dir):
    app = create_app(make_settings(mode="cloud", jwt_secret=SECRET, setup_code=CODE, web_dir=str(web_dir)))
    # The cookie is Secure, so the test client talks HTTPS like the real phone does.
    with TestClient(app, base_url="https://testserver") as client:
        assert client.post("/v1/auth/register", json=ACCOUNT).status_code == 201
        client.cookies.clear()
        yield client
    app.state.engine.dispose()


def test_the_phone_signs_in_with_a_cookie_scripts_cannot_read(phone):
    response = phone.post("/v1/auth/login", json={"username": "viet", "password": "correct horse"}, headers=WEB)
    assert response.status_code == 200 and response.json()["access_token"] == "cookie"
    cookie = response.headers["set-cookie"]
    assert "lj_session=" in cookie and "HttpOnly" in cookie and "Secure" in cookie and "SameSite=strict" in cookie
    assert phone.get("/v1/users/me", headers=WEB).json()["username"] == "viet"


def test_the_cookie_alone_is_not_enough_without_the_app_header(phone):
    phone.post("/v1/auth/login", json={"username": "viet", "password": "correct horse"}, headers=WEB)
    # A page on another site can make the browser send the cookie, but cannot add the header.
    assert phone.get("/v1/users/me").status_code == 401


def test_signing_out_clears_the_cookie(phone):
    phone.post("/v1/auth/login", json={"username": "viet", "password": "correct horse"}, headers=WEB)
    assert phone.post("/v1/auth/logout", headers=WEB).status_code == 204
    assert phone.get("/v1/users/me", headers=WEB).status_code == 401


def test_the_pc_still_gets_a_real_token(phone):
    body = phone.post("/v1/auth/login", json={"username": "viet", "password": "correct horse"}).json()
    assert body["access_token"].count(".") == 2
    assert phone.get("/v1/users/me", headers={"Authorization": f"Bearer {body['access_token']}"}).status_code == 200


def test_the_app_is_served_with_strict_rules(phone):
    page = phone.get("/")
    assert page.status_code == 200 and "LiangJie" in page.text
    assert "default-src 'self'" in page.headers["content-security-policy"] and page.headers["cache-control"] == "no-cache"
    # Any screen address opens the app; the app draws the screen.
    assert "LiangJie" in phone.get("/review").text
    assert phone.get("/sw.js").headers["cache-control"] == "no-cache"
    assert "immutable" in phone.get("/assets/app-123.js").headers["cache-control"]
    assert phone.get("/v1/nothing-here").status_code == 404
    assert "LiangJie" in phone.get("/../../etc/passwd").text  # never a file outside the app


def test_offline_reviews_are_sent_without_pulling_everything(phone):
    phone.post("/v1/auth/login", json={"username": "viet", "password": "correct horse"}, headers=WEB)
    word = phone.get("/v1/cards/new", headers=WEB).json()[0]
    card = phone.post("/v1/cards", json={"word_ids": [word["id"]]}, headers=WEB).json()[0]
    review = {"type": "review", "key": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee", "word": word["simplified"], "rating": 3,
              "duration_ms": 800, "reviewed_at": datetime.now(UTC).isoformat()}
    body = phone.post("/v1/sync", json={"cursor": 0, "changes": [review], "pull": False}, headers=WEB).json()
    assert body["applied"] == 1 and body["changes"] == []
    due = phone.get("/v1/cards/due", params={"ahead_hours": 48}, headers=WEB).json()
    assert [c["id"] for c in due] == [card["id"]] and due[0]["interval_days"] == 1
    assert phone.get("/v1/cards/due", headers=WEB).json() == []
