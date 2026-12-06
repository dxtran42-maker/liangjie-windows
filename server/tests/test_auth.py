def test_status_reports_no_users_on_a_fresh_install(client):
    assert client.get("/v1/auth/status").json() == {"has_users": False}


def test_register_then_login(client):
    created = client.post("/v1/auth/register", json={"username": "Viet", "password": "correct horse", "display_name": "Viet"})
    assert created.status_code == 201
    body = created.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["username"] == "viet"
    assert body["user"]["settings"]["daily_minutes"] == 45
    assert client.get("/v1/auth/status").json() == {"has_users": True}

    login = client.post("/v1/auth/login", json={"username": "VIET", "password": "correct horse"})
    assert login.status_code == 200
    assert login.json()["user"]["display_name"] == "Viet"


def test_duplicate_username_is_refused(auth_client):
    again = auth_client.post("/v1/auth/register", json={"username": "viet", "password": "another one", "display_name": "V"})
    assert again.status_code == 409


def test_wrong_password_is_refused(auth_client):
    response = auth_client.post("/v1/auth/login", json={"username": "viet", "password": "wrong password"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Wrong username or password."


def test_short_password_is_refused(client):
    response = client.post("/v1/auth/register", json={"username": "viet", "password": "short", "display_name": "V"})
    assert response.status_code == 422


def test_protected_routes_need_a_token(client):
    assert client.get("/v1/users/me").status_code == 401
    client.headers["Authorization"] = "Bearer not-a-token"
    assert client.get("/v1/users/me").status_code == 401


def test_refresh_and_change_password(auth_client):
    assert auth_client.post("/v1/auth/refresh").status_code == 200
    bad = auth_client.post("/v1/auth/password", json={"current_password": "nope", "new_password": "new password 1"})
    assert bad.status_code == 400
    ok = auth_client.post("/v1/auth/password", json={"current_password": "correct horse", "new_password": "new password 1"})
    assert ok.status_code == 204
    assert auth_client.post("/v1/auth/login", json={"username": "viet", "password": "new password 1"}).status_code == 200


def test_update_profile_and_settings(auth_client):
    response = auth_client.patch("/v1/users/me", json={"display_name": "Việt", "settings": {"daily_minutes": 60, "theme": "dark"}})
    assert response.status_code == 200
    me = auth_client.get("/v1/users/me").json()
    assert me["display_name"] == "Việt"
    assert me["settings"]["daily_minutes"] == 60
    assert me["settings"]["theme"] == "dark"
    assert me["settings"]["pace_weeks"] == 24  # untouched settings keep their values


def test_invalid_settings_are_refused(auth_client):
    assert auth_client.patch("/v1/users/me", json={"settings": {"pace_weeks": 30}}).status_code == 422


def test_dates_carry_a_utc_offset(auth_client):
    """The app's date decoder needs an offset on every timestamp."""
    created_at = auth_client.get("/v1/users/me").json()["created_at"]
    assert created_at.endswith("Z") or created_at.endswith("+00:00")
